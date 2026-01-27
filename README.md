# Librarian - AI视觉偏好推荐系统

基于AI的单用户视觉偏好分析与推荐系统。通过分析视频/图片中的身体部位、服装、道具和场景，构建用户偏好模型，提供智能推荐。

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                        用户界面 (前端)                        │
│                     [待开发 - Next.js]                       │
└─────────────────────┬───────────────────────────────────────┘
                      │ HTTP REST API
┌─────────────────────▼───────────────────────────────────────┐
│                  MidwayJS 后端 (TypeScript)                  │
│  - 媒体管理 API                                               │
│  - 任务编排                                                   │
│  - 推荐API                                                    │
│  - MySQL + Redis + Milvus 集成                                │
└───┬──────────────┬──────────────┬───────────────────────────┘
    │              │              │
    │ Redis Queue  │ HTTP API     │ HTTP API
    │              │              │
┌───▼──────┐  ┌───▼──────┐  ┌───▼──────┐
│  video_  │  │ vision_  │  │  data_   │
│ splitter │─▶│ analyzer │─▶│ archiver │
│          │  │          │  │          │
│ - 场景检测│  │ - CLIP   │  │ - Milvus │
│ - 关键帧  │  │ - YOLOv8 │  │ - MySQL  │
└──────────┘  └──────────┘  └──────────┘
   Port 8000     Port 8001     Port 8002
```

## 核心功能

### 已实现
- ✅ 视频场景检测与关键帧提取
- ✅ AI特征提取 (CLIP全局嵌入 + YOLOv8身体ROI)
- ✅ 向量存储与检索 (Milvus)
- ✅ RESTful API后端 (MidwayJS)
- ✅ 基于ROI和全局特征的推荐算法
- ✅ 任务队列系统 (Redis)

### 待开发
- ⏳ 前端用户界面
- ⏳ 文件上传服务
- ⏳ 用户认证系统
- ⏳ 实时进度推送 (WebSocket)
- ⏳ 用户偏好模型训练
- ⏳ NSFW内容过滤

## 技术栈

### 后端
- **MidwayJS 3.13**: TypeScript后端框架
- **TypeORM**: MySQL ORM
- **IORedis**: Redis客户端
- **MySQL 8.0**: 元数据存储
- **Redis**: 任务队列

### AI微服务 (Python)
- **FastAPI**: API服务器
- **PySceneDetect**: 场景检测
- **OpenCV**: 视频处理
- **CLIP (ViT-B/32)**: 全局视觉嵌入 (512维)
- **YOLOv8**: 姿态估计 + 对象检测
- **PyMilvus**: 向量数据库客户端

### 向量数据库
- **Milvus 2.3+**: HNSW索引 + COSINE相似度

### 包管理
- **UV**: Python包管理器 (Workspace模式)
- **npm**: Node.js包管理器

## 快速开始

### 前置要求

**基础设施** (必须预先运行):
- MySQL 8.0 (端口 3306)
- Redis 7.0+ (端口 6379)
- Milvus 2.3+ (端口 19530)

**开发工具**:
- Python 3.11+
- Node.js 18+
- UV (Python包管理器): `pip install uv`

### 安装步骤

#### 1. 克隆仓库
```bash
git clone git@gitee.com:Cat_L/librarian.git
cd librarian
```

#### 2. 配置环境变量

复制所有 `.env.example` 文件并修改配置：

```bash
# Python微服务
cp ai_services/video_splitter/.env.example ai_services/video_splitter/.env
cp ai_services/vision_analyzer/.env.example ai_services/vision_analyzer/.env
cp ai_services/data_archiver/.env.example ai_services/data_archiver/.env

# MidwayJS后端
cp backend/.env.example backend/.env
```

编辑各 `.env` 文件，填入你的数据库密码等配置。

#### 3. 安装依赖

```bash
# Python依赖 (UV workspace模式)
cd ai_services
uv sync
cd ..

# Node.js依赖
cd backend
npm install
cd ..
```

#### 4. 启动服务

**自动启动 (推荐)**:
```bash
chmod +x startup.sh shutdown.sh
./startup.sh
```

**手动启动**:
```bash
# 窗口1: video_splitter API
cd ai_services/video_splitter
uv run python api.py

# 窗口2: video_splitter Consumer
cd ai_services/video_splitter
uv run python consumer.py

# 窗口3: vision_analyzer API
cd ai_services/vision_analyzer
uv run python api.py

# 窗口4: vision_analyzer Consumer
cd ai_services/vision_analyzer
uv run python consumer.py

# 窗口5: data_archiver API
cd ai_services/data_archiver
uv run python api.py

# 窗口6: data_archiver Consumer
cd ai_services/data_archiver
uv run python consumer.py

# 窗口7: MidwayJS Backend
cd backend
npm run dev
```

#### 5. 验证服务

```bash
# 检查所有API健康状态
curl http://localhost:8000/health  # video_splitter
curl http://localhost:8001/health  # vision_analyzer
curl http://localhost:8002/health  # data_archiver
curl http://localhost:7001/        # MidwayJS
```

#### 6. 停止服务

```bash
./shutdown.sh
```

## API使用示例

### 上传媒体文件
```bash
curl -X POST http://localhost:7001/api/media/upload \
  -H "Content-Type: application/json" \
  -d '{
    "filename": "test_video.mp4",
    "path": "/data/media/test_video.mp4"
  }'
```

### 查看任务队列状态
```bash
curl http://localhost:7001/api/task/queue-status
```

### 基于ROI推荐
```bash
curl -X POST http://localhost:7001/api/recommend/by-roi \
  -H "Content-Type: application/json" \
  -d '{
    "roiType": "legs",
    "limit": 10
  }'
```

### 搜索相似场景
```bash
curl -X POST http://localhost:7001/api/recommend/search \
  -H "Content-Type: application/json" \
  -d '{
    "imagePath": "/path/to/query.jpg",
    "limit": 20
  }'
```

完整API文档请参考：
- [AI微服务调用指南.md](./AI微服务调用指南.md)
- [MidwayJS后端开发文档.md](./MidwayJS后端开发文档.md)

## 数据流

```
1. 用户上传视频
   └─▶ MidwayJS /api/media/upload
       └─▶ 创建Media记录 (status=PENDING)
       └─▶ 推送到Redis: queue:video:split

2. video_splitter Consumer处理
   └─▶ PySceneDetect场景检测
   └─▶ OpenCV提取关键帧
   └─▶ 保存帧到磁盘
   └─▶ 推送到Redis: queue:vision:analyze

3. vision_analyzer Consumer处理
   └─▶ CLIP全局嵌入提取 (512维)
   └─▶ YOLOv8身体ROI检测 (腿/胸/臀/躯干)
   └─▶ ROI区域嵌入提取 (768维)
   └─▶ 推送到Redis: queue:data:archive

4. data_archiver Consumer处理
   └─▶ 向量写入Milvus集合
   └─▶ 元数据更新MySQL
   └─▶ 更新Media状态=COMPLETED
```

## 目录结构

```
librarian/
├── ai_services/              # Python微服务
│   ├── video_splitter/       # 视频分割服务
│   │   ├── core.py          # 场景检测核心
│   │   ├── api.py           # FastAPI服务
│   │   ├── consumer.py      # Redis消费者
│   │   ├── main.py          # CLI工具
│   │   └── .env.example
│   ├── vision_analyzer/      # 视觉分析服务
│   │   ├── core.py          # CLIP+YOLO核心
│   │   ├── api.py
│   │   ├── consumer.py
│   │   ├── main.py
│   │   └── .env.example
│   ├── data_archiver/        # 数据归档服务
│   │   ├── core.py          # Milvus+MySQL核心
│   │   ├── api.py
│   │   ├── consumer.py
│   │   ├── main.py
│   │   └── .env.example
│   ├── pyproject.toml        # Workspace根配置
│   └── uv.lock
├── backend/                  # MidwayJS后端
│   ├── src/
│   │   ├── config/          # 配置文件
│   │   ├── entity/          # TypeORM实体
│   │   ├── service/         # 业务逻辑
│   │   └── controller/      # API控制器
│   ├── package.json
│   ├── tsconfig.json
│   └── .env.example
├── data/                     # 数据目录 (gitignored)
│   ├── media/               # 原始媒体文件
│   └── frames/              # 提取的帧
├── logs/                     # 日志目录 (gitignored)
├── startup.sh               # 一键启动脚本
├── shutdown.sh              # 一键关闭脚本
└── README.md
```

## 配置说明

### Milvus集合

系统自动创建4个Milvus集合：

| 集合名 | 向量维度 | 索引类型 | 用途 |
|--------|---------|---------|------|
| `visual_global` | 512/768 | HNSW+COSINE | CLIP全局特征 |
| `visual_body_roi` | 768 | HNSW+COSINE | 身体部位ROI |
| `visual_face` | 512 | HNSW+COSINE | 面部特征 (待用) |
| `visual_fashion` | 512 | HNSW+COSINE | 服装特征 (待用) |

### MySQL数据库

TypeORM自动创建表结构 (`synchronize: true`):
- `media` - 媒体文件元数据
- `scene` - 场景片段信息
- `task` - 任务处理记录

## 性能优化

### 推荐配置
- GPU: NVIDIA 显卡 (CUDA 11.8+) 可大幅加速CLIP和YOLO推理
- CPU: 8核+
- 内存: 16GB+
- Milvus: SSD存储, 16GB+ 内存

### 调优参数
- `SCENE_THRESHOLD`: 场景切换灵敏度 (默认27.0)
- `ROI_MIN_CONFIDENCE`: ROI检测置信度阈值 (默认0.5)
- Milvus `nprobe`: 搜索精度参数 (默认10)

## 故障排查

### 常见问题

**Q: 模型下载失败 (HuggingFace超时)**
```bash
# vision_analyzer/.env
HF_ENDPOINT=https://hf-mirror.com
```

**Q: Milvus连接失败**
```bash
# 检查Milvus是否运行
docker ps | grep milvus
# 检查端口
netstat -an | grep 19530
```

**Q: 队列处理卡住**
```bash
# 查看Redis队列长度
redis-cli LLEN queue:video:split
redis-cli LLEN queue:vision:analyze
redis-cli LLEN queue:data:archive

# 清空队列
redis-cli DEL queue:video:split
```

**Q: Python服务启动失败**
```bash
# 检查依赖安装
cd ai_services
uv sync --verbose

# 查看详细日志
uv run python api.py --debug
```

## 开发计划

### v0.2 (当前)
- [x] AI微服务架构
- [x] 任务队列系统
- [x] 基础推荐API
- [ ] 端到端测试
- [ ] 前端原型

### v0.3 (规划中)
- [ ] 用户认证系统
- [ ] 文件上传服务
- [ ] WebSocket实时推送
- [ ] 偏好模型训练
- [ ] NSFW内容过滤

### v1.0 (未来)
- [ ] 批量导入工具
- [ ] 面部识别集成
- [ ] 高级推荐算法
- [ ] 多用户支持
- [ ] Docker一键部署

## 贡献指南

本项目当前为单用户私有项目，暂不接受外部贡献。

## 许可证

私有项目 - All Rights Reserved

## 联系方式

项目维护者: Cat_L  
仓库地址: https://gitee.com/Cat_L/librarian
