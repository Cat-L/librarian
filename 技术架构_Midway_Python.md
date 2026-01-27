# 技术架构设计：MidwayJS + Python 微服务

## 1. 架构总览

本系统采用 **前后端分离** + **动静分离** 的架构。
*   **控制层 (Node.js/MidwayJS)**：负责业务逻辑、任务调度、数据聚合、API 接口。
*   **计算层 (Python Microservices)**：负责 CPU/GPU 密集型的 AI 任务、视频处理、特征提取。
*   **数据层**：共享存储（NAS）、关系型数据库（MySQL/PG）、向量数据库（Milvus）。

```text
[前端 UI] <---> [MidwayJS 网关/API] <---> [Redis 消息队列] <---> [Python 异步 Worker]
                        │                         │
                        ▼                         ▼
                  [MySQL / Milvus] <---- [共享 NAS 文件存储]
```

## 2. 核心服务 (MidwayJS)

作为系统的主后端，承担 "Manager" 的角色。

*   **技术栈**：MidwayJS (TypeScript), TypeORM, Bull (队列管理), gRPC/HTTP Client。
*   **主要职责**：
    1.  **API 网关**：统一对外提供 RESTful 接口。
    2.  **资源管理**：扫描 NAS 目录，同步文件列表到数据库，维护 `Media` 实体状态（未处理、处理中、完成、失败）。
    3.  **任务调度**：
        *   将长耗时任务（如“分析视频 A”）封装为消息，推送到 Redis 队列。
        *   监控任务进度，更新数据库状态。
    4.  **推荐逻辑（轻量级）**：
        *   接收前端请求，调用 Milvus SDK 进行向量检索。
        *   根据用户行为（点赞/跳过）更新用户偏好权重（简单的加权逻辑可在 JS 层实现）。
    5.  **用户交互**：处理点赞、收藏、播放历史记录。

## 3. 计算微服务 (Python)

作为系统的 "Worker"，承担 "Processor" 的角色。建议使用 **FastAPI** 包装为服务，或直接作为 **Consumer** 监听队列。

*   **技术栈**：Python 3.9+, PyTorch, OpenCV, PySceneDetect, Ultralytics(YOLO), Transformers(CLIP), Milvus-Python-SDK。
*   **服务划分**：
    *   建议初期采用 **单体微服务 (Monolithic Python Service)**，避免过度拆分带来的运维复杂度。内部通过模块解耦。

*   **核心模块**：
    1.  **VideoProcessor**：
        *   输入：视频文件路径。
        *   逻辑：调用 PySceneDetect 切分镜头，使用 OpenCV 抽取关键帧。
        *   输出：关键帧图片保存到 NAS 指定临时目录。
    2.  **VisionAnalyzer**：
        *   输入：图片路径列表。
        *   逻辑：
            *   **Global**：CLIP 提取全图 Embedding。
            *   **Body**：AlphaPose/HRNet 提取骨架 -> 裁剪 ROI (胸/腿/臀) -> CLIP Embedding。
            *   **Object**：YOLO/Detectron2 检测物体/属性 -> Embedding/One-hot。
        *   输出：结构化特征数据。
    3.  **VectorIndexer**：
        *   输入：特征数据。
        *   逻辑：将 Embedding 和 Meta 信息写入 Milvus；将分析结果（如检测到的标签）回写 MySQL 供检索。

## 4. 通信与交互设计

### 4.1 异步任务流（核心）

适用于视频分析、全库重建索引。

1.  **MidwayJS** 发现新文件，生成 `TaskID`，状态置为 `PENDING`。
2.  **MidwayJS** 向 Redis 队列 `video_processing_queue` 发送消息：
    ```json
    {
      "task_id": "t_123456",
      "file_path": "/mnt/nas/videos/001.mp4",
      "options": { "frame_sample_rate": 1.0 }
    }
    ```
3.  **Python Worker** 监听队列，获取消息。
4.  **Python Worker** 开始处理：
    *   更新数据库任务状态为 `PROCESSING` (进度 0%)。
    *   执行抽帧、分析、入库。
    *   阶段性更新进度。
5.  **Python Worker** 完成：
    *   更新数据库任务状态为 `COMPLETED`。
    *   写入最终元数据。

### 4.2 同步调用流（可选）

适用于实时性要求高的场景，如“以图搜图”上传图片分析。

1.  用户上传一张图片到 MidwayJS。
2.  **MidwayJS** 保存图片到临时区。
3.  **MidwayJS** 发起 HTTP POST 请求给 Python 服务：`http://py-service:8000/predict/image`。
4.  **Python 服务** 快速计算 Embedding 并返回 JSON。
5.  **MidwayJS** 拿到 Embedding 后去 Milvus 查询推荐结果返回给前端。

## 5. 数据存储方案

### 5.1 文件存储 (NAS)
*   所有服务挂载同一网络路径（或本地路径）。
*   目录结构建议：
    *   `/data/raw/`：原始视频/图片库（只读）。
    *   `/data/processed/frames/`：抽取的关键帧图片。
    *   `/data/processed/crops/`：裁剪的 ROI 图片（可选，节省空间可不存，只存向量）。

### 5.2 数据库 (MySQL/PostgreSQL)
*   **Media表**：`id`, `filename`, `path`, `duration`, `status`, `created_at`
*   **Scene表**：`id`, `media_id`, `start_time`, `end_time`, `keyframe_path`
*   **Task表**：`id`, `type`, `status`, `progress`, `error_log`

### 5.3 向量数据库 (Milvus)
*   **Collection: frames**
    *   `embedding`: 512/768 dim
    *   `media_id`: int64
    *   `scene_id`: int64
    *   `roi_type`: int (0=full, 1=leg, 2=chest...)
    *   `tags`: json/array

## 6. 部署建议

*   使用 **Docker Compose** 编排整个环境。
*   容器列表：
    1.  `app-midway`: Node.js 服务
    2.  `app-python-worker`: Python 消费者服务 (GPU enabled)
    3.  `app-python-api`: Python API 服务 (可选，可与 worker 合并)
    4.  `redis`: 消息队列
    5.  `mysql`: 元数据
    6.  `milvus-standalone`: 向量库
    7.  `minio` (可选): 如果不用 NAS，可用对象存储替代文件系统
