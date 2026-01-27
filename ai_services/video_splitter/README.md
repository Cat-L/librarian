# Service A: Video Splitter (视频切片服务)

## 📌 职责
**只负责视频处理，不涉及 AI 推理。**
它是整个流水线的**起点**。

## 🛠️ 技术栈
*   **Base Image**: `python:3.9-slim` (无需 CUDA，镜像极小)
*   **Libraries**: `opencv-python-headless`, `scenedetect`, `ffmpeg`

## 🔄 流程逻辑
1.  **监听**: Redis 队列 `queue:video:split`。
2.  **输入**: `{ "media_id": 101, "file_path": "/data/raw/001.mp4" }`
3.  **处理**:
    *   使用 PySceneDetect 检测场景变化。
    *   按策略（如每场景取1帧，或每秒取1帧）抽取关键帧。
    *   图片保存至 NAS: `/data/processed/{media_id}/frame_{timestamp}.jpg`。
4.  **输出**: 发送消息到 `queue:vision:analyze`。
    *   Payload: `{ "media_id": 101, "frames": ["/data/processed/...", "..."] }`

## ⚡ 性能特征
*   **CPU 密集型**: 视频解码需要消耗大量 CPU。
*   **IO 密集型**: 需要频繁写入大量小图片文件。
*   **并发**: 建议开启多个实例并行处理不同视频。
