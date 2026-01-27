# Backend (MidwayJS)

## 📌 角色定位
系统的**大脑与指挥中心**。负责接收用户指令、管理数据状态、调度后台任务，不进行繁重的图像处理。

## 🛠️ 核心技术栈
*   **框架**: MidwayJS (TypeScript)
*   **数据库 ORM**: TypeORM (连接 MySQL)
*   **任务队列**: Bull (连接 Redis)
*   **通信协议**: HTTP (对外 API), gRPC (可选, 对内微服务)

## 🔄 核心职责与数据流
1.  **资源管理**
    *   扫描 `/data/raw` 目录，发现新视频。
    *   在 MySQL 中创建 `Media` 记录，初始状态 `PENDING`。
2.  **任务调度 (Producer)**
    *   将视频分析任务推送到 Redis 队列 `video_processing_queue`。
    *   Payload 示例: `{ "mediaId": 101, "filePath": "/data/raw/001.mp4" }`
3.  **偏好推荐**
    *   接收前端请求。
    *   调用 Milvus SDK 查询相似向量。
    *   根据 MySQL 中的用户行为数据（点赞/跳过）调整权重。

## 📂 目录规划
*   `src/controller/`: API 接口定义
*   `src/service/`: 业务逻辑 (如 `VideoService`, `RecommentService`)
*   `src/queue/`: Bull 队列配置与生产者逻辑
*   `src/entity/`: MySQL 数据库模型定义
