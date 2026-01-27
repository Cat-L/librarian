# Librarian Backend (MidwayJS)

## 📌 角色定位
系统的**大脑与指挥中心**。负责接收用户指令、管理数据状态、调度后台任务，不进行繁重的图像处理。

## 🛠️ 技术栈

- **框架**: MidwayJS 3.x
- **语言**: TypeScript
- **ORM**: TypeORM
- **数据库**: MySQL
- **缓存/队列**: Redis
- **向量检索**: Milvus（通过 data_archiver 服务）

## 📂 项目结构

```
backend/
├── src/
│   ├── config/                 # 配置文件
│   │   ├── config.default.ts   # 默认配置
│   │   └── config.local.ts     # 本地开发配置
│   ├── controller/             # 控制器
│   │   ├── media.controller.ts       # 媒体管理 API
│   │   ├── task.controller.ts        # 任务管理 API
│   │   └── recommend.controller.ts   # 推荐系统 API
│   ├── service/                # 服务层
│   │   ├── media.service.ts    # 媒体服务
│   │   ├── task.service.ts     # 任务服务
│   │   ├── queue.service.ts    # Redis 队列服务
│   │   └── milvus.service.ts   # Milvus 向量检索服务
│   ├── entity/                 # 数据库实体
│   │   ├── media.entity.ts     # 媒体实体
│   │   ├── scene.entity.ts     # 场景实体
│   │   └── task.entity.ts      # 任务实体
│   └── configuration.ts        # 应用配置
├── package.json
├── tsconfig.json
└── bootstrap.js
```

## 🚀 快速开始

### 1. 安装依赖

```bash
cd backend
npm install
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并修改配置：

```bash
cp .env.example .env
```

### 3. 启动开发服务器

```bash
npm run dev
```

服务将在 `http://localhost:7001` 启动。

### 4. 构建生产版本

```bash
npm run build
npm start
```

## 📡 API 接口

### 媒体管理 API (`/api/media`)

#### 上传媒体
```bash
POST /api/media/upload
Content-Type: application/json

{
  "filename": "video.mp4",
  "path": "/mnt/nas/videos/video.mp4",
  "duration": 120.5
}
```

#### 获取媒体列表
```bash
GET /api/media/list?page=1&pageSize=20
```

#### 获取媒体详情
```bash
GET /api/media/detail?id=123
```

#### 重新处理媒体
```bash
POST /api/media/reprocess
Content-Type: application/json

{
  "id": 123
}
```

#### 删除媒体
```bash
POST /api/media/delete
Content-Type: application/json

{
  "id": 123
}
```

### 任务管理 API (`/api/task`)

#### 获取任务列表
```bash
GET /api/task/list?page=1&pageSize=20
```

#### 获取任务详情
```bash
GET /api/task/detail?id=456
```

#### 根据媒体 ID 获取任务
```bash
GET /api/task/by-media?mediaId=123
```

#### 获取队列状态
```bash
GET /api/task/queue-status
```

#### 清空队列
```bash
POST /api/task/clear-queue
Content-Type: application/json

{
  "queueName": "queue:video:split"
}
```

### 推荐系统 API (`/api/recommend`)

#### 基于 ROI 推荐
```bash
POST /api/recommend/by-roi
Content-Type: application/json

{
  "userPreferenceVector": [0.1, 0.2, ...],
  "roiType": 1,  // 1=leg, 2=chest, 3=hip, 4=torso
  "topK": 20
}
```

#### 基于全局特征推荐
```bash
POST /api/recommend/by-global
Content-Type: application/json

{
  "embedding": [0.1, 0.2, ...],
  "topK": 20
}
```

#### 通用向量搜索
```bash
POST /api/recommend/search
Content-Type: application/json

{
  "collection_name": "visual_body_roi",
  "embedding": [0.1, 0.2, ...],
  "top_k": 10,
  "expr": "roi_type == 1"
}
```

## 🗄️ 数据库实体

### Media（媒体）
- `id`: 主键
- `filename`: 文件名
- `path`: 文件路径
- `duration`: 时长（秒）
- `status`: 状态（PENDING, PROCESSING, COMPLETED, FAILED）
- `createdAt`: 创建时间
- `updatedAt`: 更新时间

### Scene（场景）
- `id`: 主键
- `mediaId`: 关联媒体 ID
- `startTime`: 开始时间（秒）
- `endTime`: 结束时间（秒）
- `keyframePath`: 关键帧路径

### Task（任务）
- `id`: 主键
- `type`: 任务类型（VIDEO_SPLIT, VISION_ANALYZE, DATA_ARCHIVE）
- `status`: 状态（PENDING, PROCESSING, COMPLETED, FAILED）
- `progress`: 进度（0-100）
- `errorLog`: 错误日志
- `mediaId`: 关联媒体 ID
- `createdAt`: 创建时间
- `updatedAt`: 更新时间

## 🔄 完整处理流程

```
1. 用户上传媒体
   ↓
2. 创建 Media 记录（status=PENDING）
   ↓
3. 推送任务到 Redis: queue:video:split
   ↓
4. video_splitter Consumer 处理
   ↓
5. 推送任务到 Redis: queue:vision:analyze
   ↓
6. vision_analyzer Consumer 处理
   ↓
7. 推送任务到 Redis: queue:data:archive
   ↓
8. data_archiver Consumer 处理
   ↓
9. 数据写入 Milvus + MySQL
   ↓
10. 更新 Media 状态为 COMPLETED
```

## ⚙️ 环境依赖

运行前确保以下服务已启动：

- **MySQL** (端口 3306)
- **Redis** (端口 6379)
- **Milvus** (端口 19530，通过 data_archiver 访问)
- **Python AI Services**:
  - video_splitter (端口 8000)
  - vision_analyzer (端口 8001)
  - data_archiver (端口 8002)
