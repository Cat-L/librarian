# Service B: Vision Analyzer (视觉分析服务)

## 📌 职责
**只负责 AI 推理，不负责视频解码或数据库写入。**
它是整个流水线的**核心与瓶颈**。

## 🛠️ 技术栈
*   **Base Image**: `pytorch/pytorch:2.0-cuda11.7-cudnn8-runtime` (巨大，需要 GPU 支持)
*   **Libraries**: `ultralytics` (YOLO), `alphapose`, `clip`, `transformers`

## 🔄 流程逻辑
1.  **监听**: Redis 队列 `queue:vision:analyze`。
2.  **输入**: `{ "media_id": 101, "frames": ["path/to/img1.jpg", "path/to/img2.jpg"] }`
3.  **处理**:
    *   **Step 1 Global**: 读取图片，CLIP 提取全图 Embedding。
    *   **Step 2 Body**: AlphaPose 检测关键点 -> 裁剪 ROI (胸/臀/腿) -> CLIP Embedding。
    *   **Step 3 Object**: YOLO 检测物体 -> 记录标签/Embedding。
4.  **输出**: 发送消息到 `queue:data:archive`。
    *   Payload: `{ "media_id": 101, "results": [ { "frame_id": 1, "vectors": [...] }, ... ] }`

## ⚡ 性能特征
*   **GPU 密集型**: 显存是最大瓶颈。
*   **单例运行**: 除非有多张显卡，否则建议同一时间只跑一个实例，避免 OOM (Out Of Memory)。
