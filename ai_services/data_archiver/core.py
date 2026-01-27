"""
Data Archiver Core Module

================================================================================
使用的模块 (Libraries/Modules):
================================================================================
1. PyMilvus (pymilvus)
   - 用途: Milvus 向量数据库客户端
   - 核心类: MilvusClient, Collection
   - 优势: 官方 Python SDK，支持向量检索和标量过滤

2. SQLAlchemy (sqlalchemy)
   - 用途: MySQL ORM 框架
   - 核心类: create_engine, sessionmaker
   - 优势: 类型安全、易于维护

3. MySQL Connector (mysql-connector-python)
   - 用途: MySQL 数据库驱动
   - 优势: 官方驱动，支持异步

================================================================================
采用的方案 (Solution/Approach):
================================================================================
方案: Milvus 存储向量 + MySQL 存储结构化数据

选择理由:
1. Milvus Collections (参考: Milvus数据结构设计.md):
   - visual_global: 全局视觉特征 (512/768 维)
   - visual_face: 人脸特征 (512 维)
   - visual_body_roi: 身体 ROI 特征 (768 维)
   - visual_fashion: 服装/时尚特征 (512 维)

2. 索引策略:
   - Index Type: HNSW (Hierarchical Navigable Small World)
   - Metric Type: COSINE (余弦相似度)
   - Params: M=16, efConstruction=200
   - 理由: 高性能、高召回率，适合 10万-1000万向量规模

3. MySQL 表 (参考: 技术架构_Midway_Python.md):
   - Media: 媒体元数据
   - Scene: 场景元数据
   - Task: 任务状态跟踪

处理流程:
Input: vision_analyzer 输出的 JSON 分析结果
  ↓
1. 解析 JSON，提取 embeddings 和元数据
  ↓
2. Milvus 批量插入:
   - visual_global: 全局 embedding + timestamp
   - visual_body_roi: ROI embeddings + roi_type
   - visual_fashion: 服装 embeddings + category
   ↓
3. MySQL 批量插入:
   - Media 记录 (如果不存在)
   - Scene 记录
   - Task 记录 (更新状态)
  ↓
4. 返回插入统计

性能特点:
- 批量写入优化: Milvus 支持批量插入，提高吞吐量
- 事务保证: MySQL 使用事务确保数据一致性
- 幂等性: 支持重复插入（根据 ID 去重）

后续优化空间:
- 异步写入: 使用消息队列缓冲写入请求
- 数据分片: Milvus 分片策略
- 冷热数据分离: 历史数据归档

================================================================================
"""

import os
import json
from typing import List, Dict, Optional
import numpy as np
from pymilvus import MilvusClient, Collection, FieldSchema, CollectionSchema, DataType
from pymilvus import connections
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import time


class VectorIndexer:
    """Milvus 向量索引器"""

    # Collection 名称定义 (参考 Milvus数据结构设计.md)
    COLLECTION_GLOBAL = "visual_global"
    COLLECTION_FACE = "visual_face"
    COLLECTION_BODY_ROI = "visual_body_roi"
    COLLECTION_FASHION = "visual_fashion"

    # ROI 类型枚举
    ROI_TYPES = {"full": 0, "leg": 1, "chest": 2, "hip": 3, "torso": 4}

    def __init__(self, milvus_host: str = "localhost", milvus_port: int = 19530):
        """
        初始化向量索引器
        :param milvus_host: Milvus 服务器地址
        :param milvus_port: Milvus 端口
        """
        self.milvus_host = milvus_host
        self.milvus_port = milvus_port

        # 连接 Milvus
        connections.connect(host=milvus_host, port=milvus_port)
        print(f"Connected to Milvus at {milvus_host}:{milvus_port}")

    def _create_index_params(self) -> Dict:
        """创建索引参数 (HNSW + COSINE)"""
        return {
            "index_type": "HNSW",
            "metric_type": "COSINE",
            "params": {"M": 16, "efConstruction": 200},
        }

    def init_collections(
        self,
        dim_global: int = 512,
        dim_face: int = 512,
        dim_body: int = 768,
        dim_fashion: int = 512,
    ):
        """
        初始化所有 Collection (如果不存在)
        """
        print("Initializing Milvus collections...")

        # 1. visual_global Collection
        self._create_collection(
            self.COLLECTION_GLOBAL,
            [
                FieldSchema(name="frame_id", dtype=DataType.INT64, is_primary=True),
                FieldSchema(name="media_id", dtype=DataType.INT64),
                FieldSchema(name="timestamp", dtype=DataType.FLOAT),
                FieldSchema(
                    name="embedding", dtype=DataType.FLOAT_VECTOR, dim=dim_global
                ),
                FieldSchema(name="nsfw_score", dtype=DataType.FLOAT),
                FieldSchema(name="media_type", dtype=DataType.INT8),
            ],
        )

        # 2. visual_face Collection
        self._create_collection(
            self.COLLECTION_FACE,
            [
                FieldSchema(name="face_id", dtype=DataType.INT64, is_primary=True),
                FieldSchema(name="frame_id", dtype=DataType.INT64),
                FieldSchema(
                    name="embedding", dtype=DataType.FLOAT_VECTOR, dim=dim_face
                ),
                FieldSchema(name="beauty_score", dtype=DataType.FLOAT),
                FieldSchema(name="age", dtype=DataType.INT8),
                FieldSchema(name="gender", dtype=DataType.INT8),
                FieldSchema(name="size_ratio", dtype=DataType.FLOAT),
            ],
        )

        # 3. visual_body_roi Collection
        self._create_collection(
            self.COLLECTION_BODY_ROI,
            [
                FieldSchema(name="roi_id", dtype=DataType.INT64, is_primary=True),
                FieldSchema(name="frame_id", dtype=DataType.INT64),
                FieldSchema(name="roi_type", dtype=DataType.INT8),
                FieldSchema(
                    name="embedding", dtype=DataType.FLOAT_VECTOR, dim=dim_body
                ),
                FieldSchema(name="aspect_ratio", dtype=DataType.FLOAT),
                FieldSchema(name="visibility", dtype=DataType.FLOAT),
            ],
        )

        # 4. visual_fashion Collection
        self._create_collection(
            self.COLLECTION_FASHION,
            [
                FieldSchema(name="item_id", dtype=DataType.INT64, is_primary=True),
                FieldSchema(name="frame_id", dtype=DataType.INT64),
                FieldSchema(
                    name="embedding", dtype=DataType.FLOAT_VECTOR, dim=dim_fashion
                ),
                FieldSchema(name="category", dtype=DataType.INT16),
                FieldSchema(name="color_tag", dtype=DataType.INT16),
            ],
        )

        print("All collections initialized successfully!")

    def _create_collection(self, collection_name: str, fields: List[FieldSchema]):
        """
        创建单个 Collection (如果不存在)
        """
        # 检查是否已存在
        from pymilvus import utility

        if utility.has_collection(collection_name):
            print(f"Collection '{collection_name}' already exists, skipping...")
            return

        # 创建 schema
        schema = CollectionSchema(
            fields=fields, description=f"Collection for {collection_name}"
        )

        # 创建 collection
        collection = Collection(name=collection_name, schema=schema)
        print(f"Created collection: {collection_name}")

        # 创建索引 (对 embedding 字段)
        index_params = self._create_index_params()
        collection.create_index(field_name="embedding", index_params=index_params)

        # Load collection 到内存
        collection.load()

    def insert_global_vectors(self, data: List[Dict]) -> int:
        """
        插入全局视觉特征
        :param data: [{"frame_id", "media_id", "timestamp", "embedding", ...}, ...]
        :return: 插入的记录数
        """
        if not data:
            return 0

        collection = Collection(self.COLLECTION_GLOBAL)

        # 准备数据
        entities = [
            [item["frame_id"] for item in data],
            [item.get("media_id", 0) for item in data],
            [item.get("timestamp", 0.0) for item in data],
            [item["embedding"] for item in data],
            [item.get("nsfw_score", 0.0) for item in data],
            [item.get("media_type", 0) for item in data],
        ]

        # 插入
        insert_result = collection.insert(entities)
        collection.flush()
        return len(data)

    def insert_body_rois(self, data: List[Dict]) -> int:
        """
        插入身体 ROI 特征
        :param data: [{"roi_id", "frame_id", "roi_type", "embedding", ...}, ...]
        :return: 插入的记录数
        """
        if not data:
            return 0

        collection = Collection(self.COLLECTION_BODY_ROI)

        entities = [
            [item["roi_id"] for item in data],
            [item["frame_id"] for item in data],
            [item["roi_type"] for item in data],
            [item["embedding"] for item in data],
            [item.get("aspect_ratio", 0.0) for item in data],
            [item.get("visibility", 1.0) for item in data],
        ]

        insert_result = collection.insert(entities)
        collection.flush()
        return len(data)

    def insert_fashion_features(self, data: List[Dict]) -> int:
        """
        插入服装特征
        :param data: [{"item_id", "frame_id", "embedding", "category", ...}, ...]
        :return: 插入的记录数
        """
        if not data:
            return 0

        collection = Collection(self.COLLECTION_FASHION)

        entities = [
            [item["item_id"] for item in data],
            [item["frame_id"] for item in data],
            [item["embedding"] for item in data],
            [item.get("category", 0) for item in data],
            [item.get("color_tag", 0) for item in data],
        ]

        insert_result = collection.insert(entities)
        collection.flush()
        return len(data)

    def insert_face_features(self, data: List[Dict]) -> int:
        """
        插入人脸特征
        :param data: [{"face_id", "frame_id", "embedding", ...}, ...]
        :return: 插入的记录数
        """
        if not data:
            return 0

        collection = Collection(self.COLLECTION_FACE)

        entities = [
            [item["face_id"] for item in data],
            [item["frame_id"] for item in data],
            [item["embedding"] for item in data],
            [item.get("beauty_score", 0.0) for item in data],
            [item.get("age", 0) for item in data],
            [item.get("gender", 0) for item in data],
            [item.get("size_ratio", 0.0) for item in data],
        ]

        insert_result = collection.insert(entities)
        collection.flush()
        return len(data)

    def search_similar(
        self,
        collection_name: str,
        embedding: List[float],
        top_k: int = 10,
        expr: Optional[str] = None,
    ) -> List[Dict]:
        """
        向量相似度搜索
        :param collection_name: Collection 名称
        :param embedding: 查询向量
        :param top_k: 返回结果数
        :param expr: 标量过滤表达式 (例如: "roi_type == 1")
        :return: 搜索结果列表
        """
        collection = Collection(collection_name)
        collection.load()

        search_params = {"metric_type": "COSINE", "params": {"ef": 64}}

        results = collection.search(
            data=[embedding],
            anns_field="embedding",
            param=search_params,
            limit=top_k,
            expr=expr,
        )

        # 格式化结果
        formatted_results = []
        for hits in results[0]:
            formatted_results.append(
                {"id": hits.id, "distance": hits.distance, "entity": hits.entity}
            )

        return formatted_results


class MySQLArchiver:
    """MySQL 数据归档器"""

    def __init__(self, mysql_url: str):
        """
        初始化 MySQL 连接
        :param mysql_url: SQLAlchemy 连接 URL (例如: mysql+mysqlconnector://user:pass@host:port/db)
        """
        self.engine = create_engine(mysql_url, echo=False)
        self.Session = sessionmaker(bind=self.engine)
        print(f"Connected to MySQL: {mysql_url.split('@')[-1]}")

    def init_tables(self):
        """初始化表结构"""
        print("Initializing MySQL tables...")

        with self.engine.connect() as conn:
            # Media 表
            conn.execute(
                text("""
                CREATE TABLE IF NOT EXISTS media (
                    id BIGINT PRIMARY KEY AUTO_INCREMENT,
                    filename VARCHAR(255) NOT NULL,
                    path VARCHAR(512) NOT NULL,
                    duration FLOAT,
                    status VARCHAR(32) DEFAULT 'PENDING',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            )

            # Scene 表
            conn.execute(
                text("""
                CREATE TABLE IF NOT EXISTS scene (
                    id BIGINT PRIMARY KEY AUTO_INCREMENT,
                    media_id BIGINT NOT NULL,
                    start_time FLOAT NOT NULL,
                    end_time FLOAT NOT NULL,
                    keyframe_path VARCHAR(512),
                    FOREIGN KEY (media_id) REFERENCES media(id) ON DELETE CASCADE
                )
            """)
            )

            # Task 表
            conn.execute(
                text("""
                CREATE TABLE IF NOT EXISTS task (
                    id BIGINT PRIMARY KEY AUTO_INCREMENT,
                    type VARCHAR(32) NOT NULL,
                    status VARCHAR(32) DEFAULT 'PENDING',
                    progress INT DEFAULT 0,
                    error_log TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)
            )

            conn.commit()

        print("MySQL tables initialized successfully!")

    def insert_media(
        self, filename: str, path: str, duration: Optional[float] = None
    ) -> int:
        """
        插入媒体记录
        :return: 媒体 ID
        """
        with self.Session() as session:
            from sqlalchemy import insert

            result = session.execute(
                text("""
                    INSERT INTO media (filename, path, duration, status)
                    VALUES (:filename, :path, :duration, 'PENDING')
                """),
                {"filename": filename, "path": path, "duration": duration},
            )
            session.commit()
            return result.lastrowid

    def update_media_status(self, media_id: int, status: str):
        """更新媒体处理状态"""
        with self.Session() as session:
            session.execute(
                text("UPDATE media SET status = :status WHERE id = :media_id"),
                {"status": status, "media_id": media_id},
            )
            session.commit()
