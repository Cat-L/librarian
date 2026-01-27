# Milvus 数据结构设计

本文档定义了单用户视觉偏好系统在 Milvus 向量数据库中的 Collection Schema 设计及索引策略。

## 1. 设计原则

1.  **多 Collection 策略**: 由于不同特征（人脸、全局、局部）的向量维度不同，且语义空间不同，**必须拆分为不同的 Collection**，而不是放在一张大表中。
2.  **标量过滤**: 充分利用 Milvus 的标量字段（Scalar Fields）进行元数据过滤（如 Media ID, ROI Type）。
3.  **ID 关联**: 所有 Collection 通过 `frame_id` 或 `media_id` 进行逻辑关联。

---

## 2. Collections 定义

我们需要至少以下 4 个核心 Collection：

### 2.1 全局视觉表征 (`visual_global`)
存储整张图片或视频帧的全局特征。

| Field Name | Type | Dimension / Max Length | Description |
| :--- | :--- | :--- | :--- |
| `frame_id` | Int64 | - | **Primary Key**, 全局唯一的帧 ID |
| `media_id` | Int64 | - | 所属视频/图片的 ID |
| `timestamp` | Float | - | 视频中的时间戳 (秒) |
| `embedding` | FloatVector | **768** (SigLIP) / **512** (CLIP) | 全局视觉向量 |
| `nsfw_score` | Float | - | NSFW 分值 (0.0-1.0) |
| `media_type` | Int8 | - | 0: Video Frame, 1: Image |

### 2.2 人脸特征 (`visual_face`)
存储检测到的人脸 ROI 特征。一张图可能对应多条记录。

| Field Name | Type | Dimension / Max Length | Description |
| :--- | :--- | :--- | :--- |
| `face_id` | Int64 | - | **Primary Key**, 全局唯一的人脸 ID |
| `frame_id` | Int64 | - | 关联到 `visual_global` |
| `embedding` | FloatVector | **512** (InsightFace) | 人脸识别/特征向量 |
| `beauty_score` | Float | - | 美学评分 |
| `age` | Int8 | - | 预测年龄 |
| `gender` | Int8 | - | 预测性别 (0:F, 1:M) |
| `size_ratio` | Float | - | 人脸面积占全图比例 |

### 2.3 局部/身体 ROI 特征 (`visual_body_roi`)
存储分割出的身体部位（腿、躯干等）特征。

| Field Name | Type | Dimension / Max Length | Description |
| :--- | :--- | :--- | :--- |
| `roi_id` | Int64 | - | **Primary Key** |
| `frame_id` | Int64 | - | 关联 ID |
| `roi_type` | Int8 | - | 枚举: 1=Legs, 2=Torso, 3=Chest, 4=Hip... |
| `embedding` | FloatVector | **768** (SigLIP) | 局部视觉向量 |
| `aspect_ratio` | Float | - | ROI 的宽高比 |
| `visibility` | Float | - | 可见度/遮挡程度 |

### 2.4 服装与时尚特征 (`visual_fashion`)
存储检测到的服装特征。

| Field Name | Type | Dimension / Max Length | Description |
| :--- | :--- | :--- | :--- |
| `item_id` | Int64 | - | **Primary Key** |
| `frame_id` | Int64 | - | 关联 ID |
| `embedding` | FloatVector | **512** (FashionCLIP) | 服装特征向量 |
| `category` | Int16 | - | 类别 ID (e.g., Dress, Skirt) |
| `color_tag` | Int16 | - | 颜色标签 ID |

---

## 3. 索引策略 (Indexing)

鉴于单用户系统的向量规模通常在 **10万 ~ 1000万** 级别：

*   **Index Type**: **HNSW** (Hierarchical Navigable Small World)
    *   **理由**: 目前性能最均衡的索引，查询速度极快，召回率高，非常适合内存充足的单机环境。
*   **Metric Type**: **COSINE** (余弦相似度)
    *   **理由**: 绝大多数深度学习模型（CLIP, InsightFace）产生的向量都需要用余弦相似度或内积来衡量距离。
*   **Params**:
    *   `M`: 16 ~ 32
    *   `efConstruction`: 200 ~ 500

---

## 4. 推荐查询示例 (Pseudocode)

当系统需要推荐"用户喜欢的长腿风格"时：

```python
# 1. 获取用户偏好的"腿部向量质心"
user_leg_pref_vector = user_profile.get_centroid("legs")

# 2. 在 visual_body_roi 集合中搜索
results = milvus.search(
    collection_name="visual_body_roi",
    data=[user_leg_pref_vector],
    anns_field="embedding",
    param={"metric_type": "COSINE", "params": {"ef": 64}},
    limit=100,
    expr="roi_type == 1"  # 仅筛选腿部
)

# 3. 聚合结果，获取对应的 frame_id
frame_ids = [hit.entity.get("frame_id") for hit in results]

# 4. 进一步查询这些 frame_id 的全局信息用于展示
global_infos = milvus.query(
    collection_name="visual_global",
    expr=f"frame_id in {frame_ids}"
)
```
