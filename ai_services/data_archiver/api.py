"""
Data Archiver API Server
基于 FastAPI 的 HTTP 接口服务
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import os

from core import VectorIndexer, MySQLArchiver

app = FastAPI(
    title="Data Archiver API", description="数据归档和向量检索服务", version="0.1.0"
)


class ArchiveRequest(BaseModel):
    results: List[dict]
    media_id: Optional[int] = None


class ArchiveResponse(BaseModel):
    success: bool
    message: str
    stats: dict


class SearchRequest(BaseModel):
    collection_name: str
    embedding: List[float]
    top_k: Optional[int] = 10
    expr: Optional[str] = None


class InitRequest(BaseModel):
    dim_global: Optional[int] = 512
    dim_face: Optional[int] = 512
    dim_body: Optional[int] = 768
    dim_fashion: Optional[int] = 512


@app.get("/")
async def root():
    """根路径"""
    return {"service": "data-archiver", "status": "running", "version": "0.1.0"}


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/init")
async def init_databases(request: InitRequest):
    """
    初始化 Milvus Collections 和 MySQL Tables

    **请求体**:
    - dim_global: 全局特征维度（可选，默认 512）
    - dim_face: 人脸特征维度（可选，默认 512）
    - dim_body: 身体 ROI 特征维度（可选，默认 768）
    - dim_fashion: 服装特征维度（可选，默认 512）
    """
    try:
        # 初始化向量索引器
        indexer = VectorIndexer(
            milvus_host=os.getenv("MILVUS_HOST", "localhost"),
            milvus_port=int(os.getenv("MILVUS_PORT", 19530)),
        )
        indexer.init_collections(
            dim_global=request.dim_global,
            dim_face=request.dim_face,
            dim_body=request.dim_body,
            dim_fashion=request.dim_fashion,
        )

        # 初始化 MySQL（如果配置了）
        mysql_url = os.getenv("MYSQL_URL")
        if mysql_url:
            archiver = MySQLArchiver(mysql_url)
            archiver.init_tables()

        return {"success": True, "message": "Databases initialized successfully"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Initialization error: {str(e)}")


@app.post("/archive", response_model=ArchiveResponse)
async def archive_data(request: ArchiveRequest):
    """
    归档分析结果到 Milvus

    **请求体**:
    - results: vision_analyzer 输出的分析结果列表
    - media_id: 媒体 ID（可选）

    **返回**:
    - stats: 插入统计信息
    """
    try:
        # 初始化向量索引器
        indexer = VectorIndexer(
            milvus_host=os.getenv("MILVUS_HOST", "localhost"),
            milvus_port=int(os.getenv("MILVUS_PORT", 19530)),
        )

        # 准备批量数据
        global_data = []
        body_roi_data = []
        fashion_data = []

        # 分配 ID
        import time

        frame_id_base = int(time.time() * 1000)

        for i, result in enumerate(request.results):
            frame_id = frame_id_base + i

            # 1. 全局特征
            if "global_embedding" in result:
                global_data.append(
                    {
                        "frame_id": frame_id,
                        "media_id": request.media_id or 0,
                        "timestamp": 0.0,
                        "embedding": result["global_embedding"],
                        "nsfw_score": 0.0,
                        "media_type": 0,
                    }
                )

            # 2. 身体 ROI 特征
            if "rois" in result:
                for roi in result["rois"]:
                    roi_data = {
                        "roi_id": int(f"{frame_id}{roi['roi_type']}{len(roi_data)}"),
                        "frame_id": frame_id,
                        "roi_type": roi["roi_type"],
                        "embedding": roi["embedding"],
                        "aspect_ratio": 0.0,
                        "visibility": 1.0,
                    }
                    body_roi_data.append(roi_data)

        # 批量插入 Milvus
        stats = {}

        if global_data:
            count = indexer.insert_global_vectors(global_data)
            stats["global_vectors"] = count

        if body_roi_data:
            count = indexer.insert_body_rois(body_roi_data)
            stats["body_rois"] = count

        if fashion_data:
            count = indexer.insert_fashion_features(fashion_data)
            stats["fashion_features"] = count

        return ArchiveResponse(
            success=True, message="Data archived successfully", stats=stats
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Archive error: {str(e)}")


@app.post("/search")
async def search_vectors(request: SearchRequest):
    """
    向量相似度搜索

    **请求体**:
    - collection_name: Collection 名称 (visual_global, visual_body_roi, visual_fashion, visual_face)
    - embedding: 查询向量
    - top_k: 返回结果数（可选，默认 10）
    - expr: 标量过滤表达式（可选，例如: "roi_type == 1"）

    **返回**:
    - results: 搜索结果列表
    """
    try:
        # 初始化向量索引器
        indexer = VectorIndexer(
            milvus_host=os.getenv("MILVUS_HOST", "localhost"),
            milvus_port=int(os.getenv("MILVUS_PORT", 19530)),
        )

        # 执行搜索
        results = indexer.search_similar(
            collection_name=request.collection_name,
            embedding=request.embedding,
            top_k=request.top_k,
            expr=request.expr,
        )

        return {"success": True, "results": results}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8002)
