# AI 模型选型与技术路线

本文档详细列出了单用户视觉偏好系统中各功能模块所选用的 AI 模型及技术路线，基于项目需求（单用户、内源、视觉驱动）制定。

## 1. 核心模型选型总览

| 功能模块 | 推荐模型 / 技术 | 选型理由 | 备注 |
| :--- | :--- | :--- | :--- |
| **全局审美 / 风格** | **SigLIP** (首选) 或 OpenCLIP (ViT-H/G) | SigLIP 在审美评分和风格识别上优于标准 CLIP，适合捕捉"氛围感"。 | 用于召回和整体风格匹配。 |
| **人脸分析 & 美度** | **InsightFace** (AntelopeV2 / Buffalo_l) + **Face Quality Assessment** | 业界最强人脸分析库，提供高精度 Embedding、属性（年龄/性别）及质量评分。 | 需结合美学评分模型(Face Aesthetic)输出 scalar 分数。 |
| **人体姿态 & 比例** | **OpenPose** 或 **MediaPipe Pose** | 能精确提取关键点（肩/腰/臀/腿），用于计算黄金比例（如腿身比、腰臀比）。 | CLIP 无法感知几何比例，必须用专用模型。 |
| **人体解析 (ROI)** | **SCHP** (Self-Correction for Human Parsing) 或 **DensePose** | 能将人体精准分割为面部、躯干、手臂、腿部、服装等语义区域。 | 用于提取局部 ROI 图片。 |
| **衣物 & 穿搭** | **FashionCLIP** 或 **DeepFashion2** 模型 | 专门针对服装微调的 CLIP，能识别袖长、领型、材质和风格。 | 弥补通用 CLIP 在细粒度服装属性上的不足。 |
| **通用物体检测** | **YOLOv8** / **Detectron2** | 速度快，生态成熟，用于检测道具（如眼镜、乐器）和场景元素。 | 用于生成 Object Tags。 |
| **视频抽帧** | **PySceneDetect** | 基于内容感知（Content-aware）的场景切分，避免无效抽帧。 | 配合 ffmpeg 使用。 |

---

## 2. 详细技术路线

### 2.1 视频预处理与抽帧 (Video Processing)
*   **工具**: `PySceneDetect`, `FFmpeg`
*   **策略**:
    1.  **场景切分**: 使用 `detect-content` 模式识别镜头切换。
    2.  **长视频优化**: 
        *   **Frame Skip**: 跳过无变化片段。
        *   **下采样**: 降低分辨率进行初筛。
        *   **并行处理**: 多 Worker 并发处理不同视频文件。
    3.  **镜头内抽帧**: 对每个 Scene，计算帧间差分或使用轻量级 Embedding 聚类，提取最具代表性的 1-3 帧。

### 2.2 人体解析流水线 (Human Parsing Pipeline)
*   **输入**: 单帧图片 / 关键帧
*   **流程**:
    1.  **Detection**: 使用 YOLOv8-Person 检测画面中所有人体。
    2.  **Pose Estimation**: 对每个人体 bbox 运行 OpenPose/MediaPipe，获取 18/25 个关键点。
    3.  **Attribute Calculation**: 基于关键点坐标计算几何特征（如 `leg_length / height`）。
    4.  **Segmentation**: 运行 SCHP 获取像素级 Mask。
    5.  **ROI Crop**: 根据 Mask 和关键点，裁剪出 `face`, `torso`, `legs`, `feet` 等局部图像（在此阶段应用 Padding 和 Background Blur 以减少背景干扰）。

### 2.3 特征提取与向量化 (Feature Extraction)
*   **多模态融合**: 不将所有特征 concat 成一个大向量，而是保持独立。
*   **Embedding 映射**:
    *   `Global Image` -> **SigLIP** -> `global_emb (768d)`
    *   `Face ROI` -> **InsightFace** -> `face_emb (512d)`
    *   `Face ROI` -> **Face Aesthetic** -> `beauty_score (scalar)`
    *   `Body ROI` (Legs/Torso) -> **SigLIP/FashionCLIP** -> `body_emb (512d/768d)`
    *   `Fashion ROI` -> **FashionCLIP** -> `fashion_emb (512d)`

### 2.4 NSFW 处理策略
*   **原则**: **不做过滤，只做特征**。NSFW 是视觉偏好的一部分。
*   **模型**: `nsfw_model` (如 OpenNSFW2 或专门的分类器)。
*   **输出**: 连续的分数 `nsfw_score` (0.0 - 1.0)，而非二值分类。
*   **用途**: 作为显式特征存入 Milvus，用于后续的加权或门控（Gate）。

---

## 3. 为什么不使用单一模型？

虽然 GPT-4V 或 LLaVA 等多模态大模型非常强大，但在本系统中的**偏好建模**场景下不适用：
1.  **不可控**: 大模型输出的是文本描述，难以量化"腿身比 0.618"这种几何特征。
2.  **效率低**: 对数万小时视频进行抽帧分析，大模型成本过高且速度慢。
3.  **精度不够**: 通用模型对"人脸美度"的主观打分不如专用数据集训练出来的 Aesthetic 模型稳定。
4.  **向量检索**: 我们需要的是向量（Embedding）来进行相似度搜索，而不是文本描述。

因此，**"组合式专用小模型" (Ensemble of Specialized Small Models)** 是当前工程落地的最优解。
