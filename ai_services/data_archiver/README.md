# Service C: Data Archiver (数据归档服务)

## 📌 职责
**只负责数据落盘，不进行计算。**
它是整个流水线的**终点**。

## 🛠️ 技术栈
*   **Base Image**: `python:3.9-slim`
*   **Libraries**: `pymilvus`, `sqlalchemy`, `mysql-connector-python`

## 🔄 流程逻辑
1.  **监听**: Redis 队列 `queue:data:archive`。
2.  **输入**: 包含大量向量和元数据的 JSON 对象。
3.  **处理**:
    *   **Milvus**: 将向量批量插入 `frames` 集合，建立索引。
    *   **MySQL**: 
        *   存储帧的元数据（如检测到的标签字符串）。
        *   更新 `Media` 状态为 `COMPLETED`。
        *   记录处理耗时和统计信息。
4.  **输出**: (可选) 发送 "Task Finished" 事件给 Node.js 后端。

## ⚡ 性能特征
*   **网络/IO 密集型**: 瓶颈在于数据库的写入速度。
*   **轻量级**: 占用资源极少。
