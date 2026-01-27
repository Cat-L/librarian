# AI Services - Vision API

## 📌 角色定位
系统的**实时推理引擎**。不同于 `processor` 的离线批处理，`vision_api` 提供低延迟的 HTTP/RPC 接口，响应前端或 Node.js 的即时请求。

## 🛠️ 核心技术栈
*   **框架**: FastAPI (Python)
*   **服务器**: Uvicorn / Gunicorn
*   **模型**: CLIP (Text/Image Encoder), ONNX Runtime (用于加速轻量模型)

## ⚡ 核心功能 (Endpoints)

### 1. 文本向量化 (Text Embedding)
*   **场景**: 文本搜图、标签匹配。
*   **输入**: `text: str` (例如 "穿红裙子的女孩")
*   **处理**: 使用 CLIP Text Encoder 计算向量。
*   **输出**: `vector: List[float]` (512维)
*   **调用方**: MidwayJS (在构建复杂查询条件时调用)

### 2. 图片向量化 (Image Embedding)
*   **场景**: 以图搜图 (Image-to-Image Search)。
*   **输入**: `image: UploadFile` 或 `image_path: str`
*   **处理**: 预处理 -> CLIP Image Encoder。
*   **输出**: `vector: List[float]`
*   **调用方**: MidwayJS (用户上传图片时调用)

### 3. 实时相似度打分 (On-demand Scoring)
*   **场景**: 推荐列表重排 (Reranking)。
*   **输入**: `candidate_vectors: List[List[float]]`, `user_preference_vector: List[float]`
*   **处理**: 计算余弦相似度矩阵 (利用 NumPy/PyTorch 的矩阵加速能力，比 Node.js 快得多)。
*   **输出**: `scores: List[float]`
*   **调用方**: MidwayJS

## 🚀 启动方式
```bash
# 开发模式
uvicorn app:app --reload --port 8000
```
