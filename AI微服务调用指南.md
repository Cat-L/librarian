# Librarian AI 微服务调用指南

## 概述

Librarian AI 微服务系统包含三个核心服务，用于视频内容分析和处理：

1. **video_splitter** - 视频场景切分和关键帧提取
2. **vision_analyzer** - AI 视觉特征提取（CLIP + YOLO）
3. **data_archiver** - 数据归档（Milvus + MySQL）

每个服务都支持 **HTTP API (FastAPI)** 和 **Redis Consumer (异步任务)** 两种调用方式。

### 服务架构

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  video_splitter │     │ vision_analyzer │     │  data_archiver  │
│     端口: 8000   │────▶│    端口: 8001    │────▶│    端口: 8002   │
│                 │     │                 │     │                 │
│ • 视频场景检测    │     │ • CLIP 全局特征   │     │ • Milvus 向量存储│
│ • 关键帧提取      │     │ • YOLO 物体检测   │     │ • MySQL 元数据  │
└─────────────────┘     └─────────────────┘     └─────────────────┘
        │                         │                         │
        │                         │                         │
        ▼                         ▼                         ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│queue:video:split│     │queue:vision:    │     │queue:data:archive│
│                 │     │analyze          │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

## 1. HTTP API 调用详解

### 1.1 video_splitter 服务（端口：8000）

#### 启动命令
```bash
cd ai_services/video_splitter
python api.py
```

#### API 端点

##### 健康检查
```bash
curl http://localhost:8000/health
```

##### 同步视频切分
```bash
curl -X POST http://localhost:8000/split \
  -H "Content-Type: application/json" \
  -d '{
    "file_path": "/path/to/video.mp4",
    "output_dir": "/output/path",
    "threshold": 27.0,
    "min_scene_len": 1.0
  }'
```

**请求体格式（JSON Schema）**:
```json
{
  "file_path": "string",      // 视频文件路径（必需）
  "output_dir": "string",     // 输出目录（可选，默认为 {file_path}_frames）
  "threshold": "number",      // 场景检测阈值（可选，默认 27.0）
  "min_scene_len": "number"    // 最小场景长度（可选，默认 1.0 秒）
}
```

**响应体格式**:
```json
{
  "success": true,
  "message": "Video processed successfully",
  "frame_count": 10,
  "scene_count": 5,
  "output_dir": "/output/path"
}
```

##### 异步视频切分
```bash
curl -X POST http://localhost:8000/split_async \
  -H "Content-Type: application/json" \
  -d '{
    "file_path": "/path/to/video.mp4",
    "threshold": 27.0,
    "min_scene_len": 1.0
  }'
```

**响应体格式**:
```json
{
  "success": true,
  "message": "Video processing started in background",
  "file_path": "/path/to/video.mp4"
}
```

### 1.2 vision_analyzer 服务（端口：8001）

#### 启动命令
```bash
cd ai_services/vision_analyzer
python api.py
```

#### API 端点

##### 健康检查
```bash
curl http://localhost:8001/health
```

##### 单图分析
```bash
curl -X POST http://localhost:8001/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "image_path": "/path/to/image.jpg",
    "device": "cuda"
  }'
```

**请求体格式**:
```json
{
  "image_path": "string",  // 图片文件路径（必需）
  "device": "string"       // 计算设备（可选，默认 "cuda"）
}
```

**响应体格式**:
```json
{
  "success": true,
  "image_path": "/path/to/image.jpg",
  "global_embedding": [0.1, 0.2, ...],  // 512维CLIP向量
  "rois": [                              // 身体ROI列表
    {
      "type": "leg",
      "roi_type": 1,
      "bbox": [x, y, w, h],
      "embedding": [0.1, 0.2, ...]
    },
    ...
  ],
  "objects": [                          // 检测到的物体列表
    {
      "label": "person",
      "confidence": 0.95,
      "bbox": [x, y, w, h]
    },
    ...
  ]
}
```

##### 批量分析
```bash
curl -X POST http://localhost:8001/analyze_batch \
  -H "Content-Type: application/json" \
  -d '{
    "image_paths": [
      "/path/to/image1.jpg",
      "/path/to/image2.jpg"
    ],
    "device": "cuda"
  }'
```

**响应体格式**:
```json
{
  "success": true,
  "total": 2,
  "success_count": 2,
  "error_count": 0,
  "results": [
    // 同单图分析的响应格式
  ]
}
```

### 1.3 data_archiver 服务（端口：8002）

#### 启动命令
```bash
cd ai_services/data_archiver
python api.py
```

#### API 端点

##### 健康检查
```bash
curl http://localhost:8002/health
```

##### 初始化数据库
```bash
curl -X POST http://localhost:8002/init \
  -H "Content-Type: application/json" \
  -d '{
    "dim_global": 512,
    "dim_face": 512,
    "dim_body": 768,
    "dim_fashion": 512
  }'
```

**请求体格式**:
```json
{
  "dim_global": 512,   // 全局特征维度（可选，默认 512）
  "dim_face": 512,     // 人脸特征维度（可选，默认 512）
  "dim_body": 768,     // 身体 ROI 特征维度（可选，默认 768）
  "dim_fashion": 512   // 服装特征维度（可选，默认 512）
}
```

##### 数据归档
```bash
curl -X POST http://localhost:8002/archive \
  -H "Content-Type: application/json" \
  -d '{
    "results": [
      // vision_analyzer 输出的分析结果列表
    ],
    "media_id": 123
  }'
```

**响应体格式**:
```json
{
  "success": true,
  "message": "Data archived successfully",
  "stats": {
    "global_vectors": 10,
    "body_rois": 25,
    "fashion_features": 0
  }
}
```

##### 向量搜索
```bash
curl -X POST http://localhost:8002/search \
  -H "Content-Type: application/json" \
  -d '{
    "collection_name": "visual_global",
    "embedding": [0.1, 0.2, ...],
    "top_k": 10,
    "expr": "media_type == 0"
  }'
```

**请求体格式**:
```json
{
  "collection_name": "string",  // Collection 名称
                               // (visual_global, visual_face, visual_body_roi, visual_fashion)
  "embedding": [number],       // 查询向量（必需）
  "top_k": number,             // 返回结果数（可选，默认 10）
  "expr": "string"             // 标量过滤表达式（可选）
}
```

**响应体格式**:
```json
{
  "success": true,
  "results": [
    {
      "id": 12345,
      "distance": 0.123,
      "entity": {
        "frame_id": 12345,
        "media_id": 123,
        // ...其他字段
      }
    },
    ...
  ]
}
```

## 2. Redis Consumer 调用详解

### 2.1 video_splitter Consumer

#### 启动命令
```bash
cd ai_services/video_splitter
python consumer.py
```

#### 监听的队列名称
- **输入队列**: `queue:video:split`
- **输出队列**: `queue:vision:analyze`

#### 任务数据格式（输入）
```json
{
  "media_id": 101,
  "file_path": "/data/raw/001.mp4",
  "threshold": 27.0,
  "min_scene_len": 1.0
}
```

#### 任务数据格式（输出到下一队列）
```json
{
  "media_id": 101,
  "frames": [
    "/data/processed/101/frame_001.jpg",
    "/data/processed/101/frame_002.jpg",
    // ...
  ],
  "original_video": "/data/raw/001.mp4"
}
```

#### 如何推送任务到队列（redis-cli 命令）
```bash
redis-cli -h localhost -p 6379 RPUSH queue:video:split '{"media_id":101,"file_path":"/data/raw/001.mp4","threshold":27.0,"min_scene_len":1.0}'
```

### 2.2 vision_analyzer Consumer

#### 启动命令
```bash
cd ai_services/vision_analyzer
python consumer.py
```

#### 监听的队列名称
- **输入队列**: `queue:vision:analyze`
- **输出队列**: `queue:data:archive`

#### 任务数据格式（输入）
```json
{
  "media_id": 101,
  "frames": [
    "/data/processed/101/frame_001.jpg",
    "/data/processed/101/frame_002.jpg",
    // ...
  ],
  "original_video": "/data/raw/001.mp4"
}
```

#### 任务数据格式（输出到下一队列）
```json
{
  "media_id": 101,
  "results": [
    {
      "image_path": "/data/processed/101/frame_001.jpg",
      "global_embedding": [0.1, 0.2, ...],
      "rois": [
        {
          "type": "leg",
          "roi_type": 1,
          "bbox": [x, y, w, h],
          "embedding": [0.1, 0.2, ...]
        },
        // ...
      ],
      "objects": [
        {
          "label": "person",
          "confidence": 0.95,
          "bbox": [x, y, w, h]
        },
        // ...
      ]
    },
    // ...
  ],
  "original_video": "/data/raw/001.mp4",
  "frame_count": 10
}
```

#### 如何推送任务到队列（redis-cli 命令）
```bash
redis-cli -h localhost -p 6379 RPUSH queue:vision:analyze '{"media_id":101,"frames":["/data/processed/101/frame_001.jpg","/data/processed/101/frame_002.jpg"],"original_video":"/data/raw/001.mp4"}'
```

### 2.3 data_archiver Consumer

#### 启动命令
```bash
cd ai_services/data_archiver
python consumer.py
```

#### 监听的队列名称
- **输入队列**: `queue:data:archive`
- **输出队列**: 无（终点服务）

#### 任务数据格式（输入）
```json
{
  "media_id": 101,
  "results": [
    // vision_analyzer 输出的分析结果列表
  ],
  "frame_count": 10
}
```

#### 如何推送任务到队列（redis-cli 命令）
```bash
redis-cli -h localhost -p 6379 RPUSH queue:data:archive '{"media_id":101,"results":[{...}],"frame_count":10}'
```

## 3. 环境配置说明

### 3.1 通用配置（所有服务共享）

#### .env 配置示例
```ini
# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0

# 文件存储路径
OUTPUT_ROOT=/data/processed
NAS_ROOT=/data
```

### 3.2 video_splitter 配置

#### .env 配置示例
```ini
# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0

# 输出根目录
OUTPUT_ROOT=/data/processed/frames

# 场景检测参数（可选）
DEFAULT_THRESHOLD=27.0
DEFAULT_MIN_SCENE_LEN=1.0
```

### 3.3 vision_analyzer 配置

#### .env 配置示例
```ini
# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0

# 设备配置
DEVICE=cuda

# HuggingFace 镜像（加速模型下载）
HF_ENDPOINT=https://hf-mirror.com
```

### 3.4 data_archiver 配置

#### .env 配置示例
```ini
# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0

# Milvus 配置
MILVUS_HOST=localhost
MILVUS_PORT=19530

# MySQL 配置
MYSQL_URL=mysql+mysqlconnector://username:password@localhost:3306/librarian
```

## 4. 完整工作流

### 4.1 异步任务流（生产环境）

```
MidwayJS
  ↓ 推送任务
Redis: queue:video:split
  ↓ 消费者
video_splitter Consumer
  ↓ 提取帧，发送到下一队列
Redis: queue:vision:analyze
  ↓ 消费者
vision_analyzer Consumer
  ↓ 提取特征，发送到下一队列
Redis: queue:data:archive
  ↓ 消费者
data_archiver Consumer
  ↓ 写入 Milvus + MySQL
完成
```

### 4.2 同步调用流（开发/实时）

```
Frontend
  ↓
MidwayJS
  ↓ HTTP POST
video_splitter API: /split
  ↓
vision_analyzer API: /analyze_batch
  ↓
data_archiver API: /archive
  ↓
Milvus + MySQL
```

### 4.3 混合调用模式

在某些场景下，可以混合使用同步和异步调用：

1. **视频切分**（耗时）- 使用异步 Consumer
2. **特征分析**（中等耗时）- 根据 CPU/GPU 资源决定
3. **数据归档**（快速）- 使用同步 API

## 5. 快速启动指南

### 5.1 启动所有 Redis Consumer

```bash
# 终端 1: 启动 video_splitter Consumer
cd ai_services/video_splitter
python consumer.py

# 终端 2: 启动 vision_analyzer Consumer
cd ai_services/vision_analyzer
python consumer.py

# 终端 3: 启动 data_archiver Consumer
cd ai_services/data_archiver
python consumer.py
```

### 5.2 启动所有 FastAPI 服务

```bash
# 终端 4: 启动 video_splitter API
cd ai_services/video_splitter
python api.py

# 终端 5: 启动 vision_analyzer API
cd ai_services/vision_analyzer
python api.py

# 终端 6: 启动 data_archiver API
cd ai_services/data_archiver
python api.py
```

### 5.3 批量启动脚本

创建 `start_services.sh`:

```bash
#!/bin/bash

# 设置环境变量
export REDIS_HOST=localhost
export REDIS_PORT=6379
export MILVUS_HOST=localhost
export MILVUS_PORT=19530
export DEVICE=cuda
export OUTPUT_ROOT=/data/processed

# 启动 Consumers
python ai_services/video_splitter/consumer.py &
VIDEO_SPLITTER_PID=$!

python ai_services/vision_analyzer/consumer.py &
VISION_ANALYZER_PID=$!

python ai_services/data_archiver/consumer.py &
DATA_ARCHIVER_PID=$!

# 启动 API 服务
python ai_services/video_splitter/api.py &
VIDEO_SPLITTER_API_PID=$!

python ai_services/vision_analyzer/api.py &
VISION_ANALYZER_API_PID=$!

python ai_services/data_archiver/api.py &
DATA_ARCHIVER_API_PID=$!

echo "All services started!"
echo "Consumer PIDs: $VIDEO_SPLITTER_PID $VISION_ANALYZER_PID $DATA_ARCHIVER_PID"
echo "API PIDs: $VIDEO_SPLITTER_API_PID $VISION_ANALYZER_API_PID $DATA_ARCHIVER_API_PID"

# 等待所有进程
wait $VIDEO_SPLITTER_PID $VISION_ANALYZER_PID $DATA_ARCHIVER_PID $VIDEO_SPLITTER_API_PID $VISION_ANALYZER_API_PID $DATA_ARCHIVER_API_PID
```

执行：
```bash
chmod +x start_services.sh
./start_services.sh
```

## 6. 使用示例（端到端场景）

### 6.1 完整异步处理流程

1. **推送视频切分任务**
```bash
redis-cli RPUSH queue:video:split '{
  "media_id": 1001,
  "file_path": "/data/videos/sample.mp4",
  "threshold": 27.0,
  "min_scene_len": 1.0
}'
```

2. **监控处理进度**
```bash
# 检查各队列积压情况
redis-cli LLEN queue:video:split
redis-cli LLEN queue:vision:analyze
redis-cli LLEN queue:data:archive
```

3. **查询处理结果**
```bash
curl -X POST http://localhost:8002/search \
  -H "Content-Type: application/json" \
  -d '{
    "collection_name": "visual_global",
    "embedding": [0.1, 0.2, ...],
    "top_k": 10,
    "expr": "media_id == 1001"
  }'
```

### 6.2 完整同步处理流程

1. **步骤 1: 视频切分**
```bash
# 发起请求
SPLIT_RESPONSE=$(curl -s -X POST http://localhost:8000/split \
  -H "Content-Type: application/json" \
  -d '{
    "file_path": "/data/videos/sample.mp4",
    "threshold": 27.0,
    "min_scene_len": 1.0
  }')

# 提取输出目录
OUTPUT_DIR=$(echo $SPLIT_RESPONSE | jq -r '.output_dir')

# 获取提取的帧列表
FRAMES=$(ls $OUTPUT_DIR/*.jpg | jq -R -s -c 'split("\n")[:-1]')
```

2. **步骤 2: 视觉分析**
```bash
# 批量分析
ANALYZE_RESPONSE=$(curl -s -X POST http://localhost:8001/analyze_batch \
  -H "Content-Type: application/json" \
  -d "{
    \"image_paths\": $FRAMES,
    \"device\": \"cuda\"
  }")

# 提取分析结果
RESULTS=$(echo $ANALYZE_RESPONSE | jq -r '.results')
```

3. **步骤 3: 数据归档**
```bash
# 归档结果
curl -X POST http://localhost:8002/archive \
  -H "Content-Type: application/json" \
  -d "{
    \"results\": $RESULTS,
    \"media_id\": 1001
  }"
```

## 7. 故障排查建议

### 7.1 常见问题

#### Redis 连接失败
- 检查 Redis 服务是否运行: `redis-cli ping`
- 检查防火墙设置
- 验证环境变量 REDIS_HOST/REDIS_PORT

#### Milvus 连接失败
- 检查 Milvus 服务状态: `curl http://localhost:19530/health`
- 验证环境变量 MILVUS_HOST/MILVUS_PORT
- 确认 Collection 是否已初始化

#### 模型加载失败
- 检查网络连接（首次下载需要从 HuggingFace 下载模型）
- 验证 GPU 驱动: `nvidia-smi`
- 设置 HF_ENDPOINT 环境变量使用国内镜像

#### 视频处理失败
- 检查视频文件是否存在
- 验证视频格式是否支持
- 确认输出目录权限

### 7.2 日志查看

#### 查看服务日志
```bash
# 查看 Consumer 日志
tail -f /var/log/video_splitter_consumer.log
tail -f /var/log/vision_analyzer_consumer.log
tail -f /var/log/data_archiver_consumer.log

# 查看 API 服务日志
tail -f /var/log/video_splitter_api.log
tail -f /var/log/vision_analyzer_api.log
tail -f /var/log/data_archiver_api.log
```

#### 查看 Redis 队列状态
```bash
# 查看各队列长度
redis-cli LLEN queue:video:split
redis-cli LLEN queue:vision:analyze
redis-cli LLEN queue:data:archive

# 查看队列内容（不弹出）
redis-cli LRANGE queue:video:split 0 -1
```

#### 查看 Milvus 集合状态
```python
from pymilvus import utility

# 列出所有集合
print(utility.list_collections())

# 检查集合统计
from pymilvus import Collection
collection = Collection("visual_global")
print(collection.num_entities)
```

### 7.3 性能调优建议

#### video_splitter
- 多实例并行处理不同视频
- 适当调整场景检测阈值
- 使用 SSD 存储输出帧

#### vision_analyzer
- 使用 GPU 加速推理
- 考虑模型量化减少内存占用
- 批量处理多张图片提高吞吐量

#### data_archiver
- 批量插入提高写入效率
- 合理设置 Milvus 索引参数
- 考虑数据分片策略

---

*本文档基于 Librarian AI 微服务系统 v0.1.0 编写，如有更新请参考最新代码实现。*