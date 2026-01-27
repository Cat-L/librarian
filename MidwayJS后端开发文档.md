# Librarian MidwayJS 后端技术文档

## 📌 项目概述

Librarian 项目的后端基于 MidwayJS 3.x 框架开发，作为系统的"大脑与指挥中心"，负责媒体资源管理、AI 任务调度（通过 Redis 队列）、推荐系统 API（集成 Milvus 向量检索）以及数据库管理（MySQL + TypeORM）。

### 🎯 核心职责

- **媒体资源管理**：视频文件的元数据管理、状态跟踪
- **AI 任务调度**：通过 Redis 队列协调 Python AI 微服务
- **推荐系统**：基于向量检索的智能推荐 API
- **数据管理**：MySQL 数据持久化、Milvus 向量数据访问

---

## 🛠️ 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| **MidwayJS** | 3.x | 后端框架（Node.js/TypeScript） |
| **TypeORM** | 0.3.17 | ORM 框架 |
| **MySQL** | - | 关系型数据库 |
| **Redis** | - | 缓存和消息队列 |
| **Milvus** | - | 向量数据库（通过 data_archiver 微服务访问） |
| **Axios** | 1.6.0 | HTTP 客户端 |
| **Bull** | 4.11.5 | Redis 队列管理 |
| **DayJS** | 1.11.10 | 日期时间处理 |

---

## 📂 项目结构详解

```
backend/
├── src/
│   ├── config/                    # 配置文件目录
│   │   ├── config.default.ts      # 默认配置（MySQL, Redis, Koa）
│   │   └── config.local.ts        # 本地开发配置
│   ├── controller/                # 控制器层（API 端点）
│   │   ├── media.controller.ts    # 媒体管理 API
│   │   ├── task.controller.ts     # 任务管理 API
│   │   └── recommend.controller.ts # 推荐系统 API
│   ├── service/                   # 服务层（业务逻辑）
│   │   ├── media.service.ts       # 媒体服务（CRUD）
│   │   ├── task.service.ts        # 任务服务（CRUD）
│   │   ├── queue.service.ts       # Redis 队列管理
│   │   └── milvus.service.ts      # Milvus 向量检索服务
│   ├── entity/                    # 数据库实体
│   │   ├── media.entity.ts        # Media 实体
│   │   ├── scene.entity.ts        # Scene 实体
│   │   └── task.entity.ts         # Task 实体
│   └── configuration.ts           # MidwayJS 主配置
├── package.json                   # 项目依赖和脚本
├── tsconfig.json                  # TypeScript 配置
├── bootstrap.js                   # 应用启动文件
└── .env.example                   # 环境变量示例
```

---

## 🚀 快速开始指南

### 1. 环境准备

确保您的系统已安装：
- **Node.js** >= 16.0.0
- **MySQL** >= 5.7
- **Redis** >= 5.0
- **Milvus** >= 2.0（通过 data_archiver 服务访问）

### 2. 安装依赖

```bash
cd backend
npm install
```

### 3. 环境变量配置

复制环境变量示例文件并根据您的环境进行配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```bash
# MySQL 配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=librarian

# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0

# 微服务 URL
DATA_ARCHIVER_URL=http://localhost:8002
VIDEO_SPLITTER_URL=http://localhost:8000
VISION_ANALYZER_URL=http://localhost:8001
```

### 4. 启动开发服务器

```bash
npm run dev
```

服务将在 `http://localhost:7001` 启动。

### 5. 构建生产版本

```bash
# 构建应用
npm run build

# 启动生产服务器
npm start
```

---

## 📡 API 接口文档

### 🔧 媒体管理 API (`/api/media`)

#### 上传媒体并触发处理

**接口**: `POST /api/media/upload`

**请求体**:
```json
{
  "filename": "video.mp4",
  "path": "/mnt/nas/videos/video.mp4",
  "duration": 120.5
}
```

**功能**: 
1. 创建 Media 记录（初始状态为 PENDING）
2. 推送视频切分任务到 Redis 队列 `queue:video:split`

**响应**:
```json
{
  "success": true,
  "message": "Media uploaded and processing started",
  "data": {
    "id": 1,
    "filename": "video.mp4",
    "path": "/mnt/nas/videos/video.mp4",
    "duration": 120.5,
    "status": "PENDING",
    "createdAt": "2024-01-01T00:00:00.000Z",
    "updatedAt": "2024-01-01T00:00:00.000Z"
  }
}
```

**curl 示例**:
```bash
curl -X POST http://localhost:7001/api/media/upload \
  -H "Content-Type: application/json" \
  -d '{
    "filename": "sample.mp4",
    "path": "/videos/sample.mp4",
    "duration": 300
  }'
```

#### 获取媒体列表（分页）

**接口**: `GET /api/media/list`

**查询参数**:
- `page` (可选): 页码，默认为 1
- `pageSize` (可选): 每页数量，默认为 20

**curl 示例**:
```bash
curl "http://localhost:7001/api/media/list?page=1&pageSize=10"
```

#### 获取媒体详情

**接口**: `GET /api/media/detail`

**查询参数**:
- `id` (必需): 媒体 ID

**curl 示例**:
```bash
curl "http://localhost:7001/api/media/detail?id=1"
```

#### 重新处理媒体

**接口**: `POST /api/media/reprocess`

**请求体**:
```json
{
  "id": 1
}
```

**功能**: 
1. 将媒体状态重置为 PENDING
2. 重新推送任务到 Redis 队列

**curl 示例**:
```bash
curl -X POST http://localhost:7001/api/media/reprocess \
  -H "Content-Type: application/json" \
  -d '{"id": 1}'
```

#### 删除媒体

**接口**: `POST /api/media/delete`

**请求体**:
```json
{
  "id": 1
}
```

**curl 示例**:
```bash
curl -X POST http://localhost:7001/api/media/delete \
  -H "Content-Type: application/json" \
  -d '{"id": 1}'
```

---

### 📋 任务管理 API (`/api/task`)

#### 获取任务列表（分页）

**接口**: `GET /api/task/list`

**查询参数**:
- `page` (可选): 页码，默认为 1
- `pageSize` (可选): 每页数量，默认为 20

**curl 示例**:
```bash
curl "http://localhost:7001/api/task/list?page=1&pageSize=20"
```

#### 获取任务详情

**接口**: `GET /api/task/detail`

**查询参数**:
- `id` (必需): 任务 ID

**curl 示例**:
```bash
curl "http://localhost:7001/api/task/detail?id=1"
```

#### 根据媒体 ID 获取任务

**接口**: `GET /api/task/by-media`

**查询参数**:
- `mediaId` (必需): 媒体 ID

**curl 示例**:
```bash
curl "http://localhost:7001/api/task/by-media?mediaId=1"
```

#### 获取队列状态

**接口**: `GET /api/task/queue-status`

**功能**: 返回所有队列的长度和预览信息

**响应**:
```json
{
  "success": true,
  "data": [
    {
      "name": "queue:video:split",
      "length": 5,
      "preview": [
        {"media_id": 1, "file_path": "/videos/test.mp4"},
        {"media_id": 2, "file_path": "/videos/test2.mp4"}
      ]
    },
    {
      "name": "queue:vision:analyze",
      "length": 3,
      "preview": [...]
    },
    {
      "name": "queue:data:archive",
      "length": 1,
      "preview": [...]
    }
  ]
}
```

**curl 示例**:
```bash
curl "http://localhost:7001/api/task/queue-status"
```

#### 清空指定队列

**接口**: `POST /api/task/clear-queue`

**请求体**:
```json
{
  "queueName": "queue:video:split"
}
```

**curl 示例**:
```bash
curl -X POST http://localhost:7001/api/task/clear-queue \
  -H "Content-Type: application/json" \
  -d '{"queueName": "queue:video:split"}'
```

---

### 🎯 推荐系统 API (`/api/recommend`)

#### 基于 ROI 推荐

**接口**: `POST /api/recommend/by-roi`

**请求体**:
```json
{
  "userPreferenceVector": [0.1, 0.2, 0.3, ...],
  "roiType": 1,
  "topK": 20
}
```

**参数说明**:
- `userPreferenceVector`: 用户偏好向量（512 或 768 维）
- `roiType`: ROI 类型过滤 (1=leg, 2=chest, 3=hip, 4=torso)
- `topK`: 返回结果数量，默认 20

**curl 示例**:
```bash
curl -X POST http://localhost:7001/api/recommend/by-roi \
  -H "Content-Type: application/json" \
  -d '{
    "userPreferenceVector": [0.1, 0.2, 0.3, 0.4],
    "roiType": 1,
    "topK": 10
  }'
```

#### 基于全局特征推荐

**接口**: `POST /api/recommend/by-global`

**请求体**:
```json
{
  "embedding": [0.1, 0.2, 0.3, ...],
  "topK": 20
}
```

**参数说明**:
- `embedding`: 嵌入向量（512 维）
- `topK`: 返回结果数量，默认 20

**curl 示例**:
```bash
curl -X POST http://localhost:7001/api/recommend/by-global \
  -H "Content-Type: application/json" \
  -d '{
    "embedding": [0.1, 0.2, 0.3, 0.4],
    "topK": 15
  }'
```

#### 通用向量搜索

**接口**: `POST /api/recommend/search`

**请求体**:
```json
{
  "collection_name": "visual_body_roi",
  "embedding": [0.1, 0.2, 0.3, ...],
  "top_k": 10,
  "expr": "roi_type == 1"
}
```

**参数说明**:
- `collection_name`: Milvus 集合名称
- `embedding`: 搜索向量
- `top_k`: 返回结果数量，默认 10
- `expr`: 过滤表达式（可选）

**curl 示例**:
```bash
curl -X POST http://localhost:7001/api/recommend/search \
  -H "Content-Type: application/json" \
  -d '{
    "collection_name": "visual_body_roi",
    "embedding": [0.1, 0.2, 0.3, 0.4],
    "top_k": 5,
    "expr": "roi_type == 2"
  }'
```

---

## 🗄️ 数据库实体详解

### Media（媒体实体）

**文件**: `src/entity/media.entity.ts`

```typescript
{
  id: number;              // 主键（自增 bigint）
  filename: string;        // 文件名 (varchar 255)
  path: string;            // 文件路径 (varchar 512)
  duration: number;        // 时长（秒，float，可为空）
  status: MediaStatus;     // 状态（枚举）
  createdAt: Date;         // 创建时间
  updatedAt: Date;         // 更新时间
}
```

**状态枚举**:
```typescript
enum MediaStatus {
  PENDING = 'PENDING',     // 等待处理
  PROCESSING = 'PROCESSING', // 处理中
  COMPLETED = 'COMPLETED',   // 已完成
  FAILED = 'FAILED'          // 处理失败
}
```

### Scene（场景实体）

**文件**: `src/entity/scene.entity.ts`

```typescript
{
  id: number;              // 主键（自增 bigint）
  mediaId: number;         // 关联媒体 ID（外键）
  media: Media;            // 关联媒体对象
  startTime: number;       // 开始时间（秒，float）
  endTime: number;         // 结束时间（秒，float）
  keyframePath: string;    // 关键帧路径（varchar 512，可为空）
}
```

### Task（任务实体）

**文件**: `src/entity/task.entity.ts`

```typescript
{
  id: number;              // 主键（自增 bigint）
  type: TaskType;          // 任务类型（枚举）
  status: TaskStatus;      // 任务状态（枚举）
  progress: number;        // 进度（0-100，int）
  errorLog: string;        // 错误日志（text，可为空）
  mediaId: number;         // 关联媒体 ID（外键，可为空）
  createdAt: Date;         // 创建时间
  updatedAt: Date;         // 更新时间
}
```

**任务类型枚举**:
```typescript
enum TaskType {
  VIDEO_SPLIT = 'VIDEO_SPLIT',     // 视频切分
  VISION_ANALYZE = 'VISION_ANALYZE', // 视觉分析
  DATA_ARCHIVE = 'DATA_ARCHIVE'     // 数据归档
}
```

**任务状态枚举**:
```typescript
enum TaskStatus {
  PENDING = 'PENDING',       // 等待处理
  PROCESSING = 'PROCESSING', // 处理中
  COMPLETED = 'COMPLETED',   // 已完成
  FAILED = 'FAILED'          // 处理失败
}
```

---

## 🔧 服务层详解

### QueueService（Redis 队列管理）

**文件**: `src/service/queue.service.ts`

#### 队列名称定义
```typescript
private readonly QUEUE_VIDEO_SPLIT = 'queue:video:split';    // 视频切分队列
private readonly QUEUE_VISION_ANALYZE = 'queue:vision:analyze'; // 视觉分析队列
private readonly QUEUE_DATA_ARCHIVE = 'queue:data:archive';  // 数据归档队列
```

#### 主要方法

**推送视频切分任务**:
```typescript
async pushVideoSplitTask(data: QueueMessage): Promise<void>
// 推送到 queue:video:split 队列
// 数据格式: { media_id: number, file_path: string, threshold: number, min_scene_len: number }
```

**推送视觉分析任务**:
```typescript
async pushVisionAnalyzeTask(data: QueueMessage): Promise<void>
// 推送到 queue:vision:analyze 队列
```

**推送数据归档任务**:
```typescript
async pushDataArchiveTask(data: QueueMessage): Promise<void>
// 推送到 queue:data:archive 队列
```

**获取队列长度**:
```typescript
async getQueueLength(queueName: string): Promise<number>
```

**查看队列内容**:
```typescript
async peekQueue(queueName: string, start = 0, end = 10): Promise<any[]>
// 查看队列内容但不移除任务
```

**清空队列**:
```typescript
async clearQueue(queueName: string): Promise<void>
```

### MilvusService（向量检索服务）

**文件**: `src/service/milvus.service.ts`

#### 主要方法

**通用向量搜索**:
```typescript
async search(request: SearchRequest): Promise<SearchResult[]>
// 通过调用 data_archiver 微服务实现
```

**基于 ROI 推荐**:
```typescript
async recommendByROI(
  userPreferenceVector: number[],
  roiType?: number,
  topK = 20
): Promise<SearchResult[]>
// 在 visual_body_roi 集合中搜索
```

**基于全局特征推荐**:
```typescript
async recommendByGlobal(
  embedding: number[],
  topK = 20
): Promise<SearchResult[]>
// 在 visual_global 集合中搜索
```

### MediaService（媒体服务）

**文件**: `src/service/media.service.ts`

#### 主要方法

- `create(data: Partial<Media>): Promise<Media>` - 创建媒体记录
- `findById(id: number): Promise<Media>` - 根据 ID 查询媒体
- `findAll(page, pageSize): Promise<{ list, total }>` - 分页查询媒体
- `updateStatus(id, status): Promise<void>` - 更新媒体状态
- `findByStatus(status): Promise<Media[]>` - 根据状态查询媒体
- `delete(id): Promise<void>` - 删除媒体

### TaskService（任务服务）

**文件**: `src/service/task.service.ts`

#### 主要方法

- `create(data: Partial<Task>): Promise<Task>` - 创建任务
- `findById(id: number): Promise<Task>` - 根据 ID 查询任务
- `updateStatus(id, status, progress?, errorLog?): Promise<void>` - 更新任务状态
- `findByMediaId(mediaId): Promise<Task[]>` - 根据媒体 ID 查询任务
- `findAll(page, pageSize): Promise<{ list, total }>` - 分页查询任务
- `findByStatus(status): Promise<Task[]>` - 根据状态查询任务

---

## 🔄 完整工作流程图

```mermaid
graph TD
    A[用户上传媒体] --> B[创建 Media 记录<br/>status=PENDING]
    B --> C[推送任务到 Redis<br/>queue:video:split]
    C --> D[video_splitter Consumer 处理<br/>视频切分抽帧]
    D --> E[推送任务到 Redis<br/>queue:vision:analyze]
    E --> F[vision_analyzer Consumer 处理<br/>特征提取]
    F --> G[推送任务到 Redis<br/>queue:data:archive]
    G --> H[data_archiver Consumer 处理<br/>向量入库]
    H --> I[数据写入 Milvus + MySQL]
    I --> J[更新 Media 状态为 COMPLETED]
    
    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style C fill:#ffeb3b
    style D fill:#4caf50
    style E fill:#ffeb3b
    style F fill:#4caf50
    style G fill:#ffeb3b
    style H fill:#4caf50
    style I fill:#2196f3
    style J fill:#4caf50
```

---

## ⚙️ 环境配置详解

### 环境变量配置

**文件**: `.env`

```bash
# ===========================================
# MySQL 数据库配置
# ===========================================
MYSQL_HOST=localhost           # MySQL 服务器地址
MYSQL_PORT=3306               # MySQL 端口
MYSQL_USER=root               # MySQL 用户名
MYSQL_PASSWORD=your_password  # MySQL 密码
MYSQL_DATABASE=librarian      # 数据库名称

# ===========================================
# Redis 配置
# ===========================================
REDIS_HOST=localhost          # Redis 服务器地址
REDIS_PORT=6379               # Redis 端口
REDIS_PASSWORD=               # Redis 密码（可为空）
REDIS_DB=0                    # Redis 数据库编号

# ===========================================
# 微服务 URL 配置
# ===========================================
DATA_ARCHIVER_URL=http://localhost:8002      # 数据归档服务
VIDEO_SPLITTER_URL=http://localhost:8000     # 视频切分服务
VISION_ANALYZER_URL=http://localhost:8001    # 视觉分析服务
```

### MidwayJS 配置文件

**默认配置**: `src/config/config.default.ts`

```typescript
export default {
  keys: '1234567890_librarian',  // 应用密钥
  koa: {
    port: 7001,                  // 服务端口
  },
  typeorm: {
    dataSource: {
      default: {
        type: 'mysql',
        host: process.env.MYSQL_HOST || 'localhost',
        port: parseInt(process.env.MYSQL_PORT || '3306'),
        username: process.env.MYSQL_USER || 'root',
        password: process.env.MYSQL_PASSWORD || '',
        database: process.env.MYSQL_DATABASE || 'librarian',
        synchronize: true,        // 开发环境自动同步表结构
        logging: false,           // SQL 日志
        entities: ['**/entity/*{.ts,.js}'],
      },
    },
  },
  redis: {
    client: {
      port: parseInt(process.env.REDIS_PORT || '6379'),
      host: process.env.REDIS_HOST || 'localhost',
      password: process.env.REDIS_PASSWORD || '',
      db: parseInt(process.env.REDIS_DB || '0'),
    },
  },
} as MidwayConfig;
```

---

## 🎯 使用示例（端到端场景）

### 场景 1：上传视频并查看处理状态

```bash
# 1. 上传视频
curl -X POST http://localhost:7001/api/media/upload \
  -H "Content-Type: application/json" \
  -d '{
    "filename": "sample_video.mp4",
    "path": "/nas/videos/sample_video.mp4",
    "duration": 300.5
  }'

# 响应示例
# {
#   "success": true,
#   "message": "Media uploaded and processing started",
#   "data": {
#     "id": 123,
#     "filename": "sample_video.mp4",
#     "status": "PENDING",
#     ...
#   }
# }

# 2. 查看队列状态
curl "http://localhost:7001/api/task/queue-status"

# 响应示例
# {
#   "success": true,
#   "data": [
#     {
#       "name": "queue:video:split",
#       "length": 1,
#       "preview": [{"media_id": 123, "file_path": "/nas/videos/sample_video.mp4"}]
#     },
#     ...
#   ]
# }

# 3. 查看任务状态
curl "http://localhost:7001/api/task/by-media?mediaId=123"

# 4. 查看媒体状态
curl "http://localhost:7001/api/media/detail?id=123"
```

### 场景 2：推荐系统使用

```bash
# 1. 基于 ROI 推荐
curl -X POST http://localhost:7001/api/recommend/by-roi \
  -H "Content-Type: application/json" \
  -d '{
    "userPreferenceVector": [0.1, 0.2, 0.3, 0.4, 0.5],
    "roiType": 1,
    "topK": 10
  }'

# 2. 基于全局特征推荐
curl -X POST http://localhost:7001/api/recommend/by-global \
  -H "Content-Type: application/json" \
  -d '{
    "embedding": [0.1, 0.2, 0.3, 0.4, 0.5],
    "topK": 15
  }'

# 3. 通用向量搜索
curl -X POST http://localhost:7001/api/recommend/search \
  -H "Content-Type: application/json" \
  -d '{
    "collection_name": "visual_body_roi",
    "embedding": [0.1, 0.2, 0.3, 0.4, 0.5],
    "top_k": 5,
    "expr": "roi_type == 2 AND distance < 0.5"
  }'
```

---

## 🏗️ 系统架构图

```mermaid
graph TB
    subgraph "前端层"
        FE[Web Frontend]
    end
    
    subgraph "MidwayJS 后端 (7001)"
        API[API Controllers]
        SVC[Service Layer]
        DB[(MySQL Database)]
        REDIS[(Redis Queue)]
    end
    
    subgraph "Python AI 微服务"
        VS[Video Splitter<br/>8000]
        VA[Vision Analyzer<br/>8001]
        DA[Data Archiver<br/>8002]
    end
    
    subgraph "数据存储层"
        MILVUS[(Milvus Vector DB)]
        NAS[(NAS Storage)]
    end
    
    FE --> API
    API --> SVC
    SVC --> DB
    SVC --> REDIS
    REDIS --> VS
    REDIS --> VA
    REDIS --> DA
    DA --> MILVUS
    VS --> NAS
    VA --> NAS
    SVC -.-> DA
    DA --> MILVUS
    
    style FE fill:#e1f5fe
    style API fill:#f3e5f5
    style SVC fill:#f3e5f5
    style DB fill:#c8e6c9
    style REDIS fill:#ffecb3
    style VS fill:#4caf50
    style VA fill:#4caf50
    style DA fill:#4caf50
    style MILVUS fill:#c8e6c9
    style NAS fill:#c8e6c9
```

---

## 🛠️ 开发指南

### 如何添加新 API 接口

1. **创建控制器方法**:
   ```typescript
   // src/controller/example.controller.ts
   @Controller('/api/example')
   export class ExampleController {
     @Inject()
     exampleService: ExampleService;

     @Post('/new-endpoint')
     async newEndpoint(@Body() body: any) {
       const result = await this.exampleService.doSomething(body);
       return { success: true, data: result };
     }
   }
   ```

2. **实现服务逻辑**:
   ```typescript
   // src/service/example.service.ts
   @Provide()
   export class ExampleService {
     async doSomething(data: any): Promise<any> {
       // 业务逻辑实现
     }
   }
   ```

### 如何添加新实体

1. **创建实体文件**:
   ```typescript
   // src/entity/example.entity.ts
   import { Entity, Column, PrimaryGeneratedColumn } from 'typeorm';

   @Entity('example')
   export class Example {
     @PrimaryGeneratedColumn('increment', { type: 'bigint' })
     id: number;

     @Column({ type: 'varchar', length: 255 })
     name: string;
   }
   ```

2. **TypeORM 会自动同步表结构**（开发环境中）

### 如何使用 TypeORM 进行数据库迁移

1. **生成迁移文件**:
   ```bash
   npx typeorm migration:generate -n MigrationName
   ```

2. **运行迁移**:
   ```bash
   npx typeorm migration:run
   ```

### 测试命令

```bash
# 运行测试
npm run test

# 运行测试并生成覆盖率报告
npm run cov

# 代码检查
npm run lint
```

---

## 🚨 故障排查建议

### 常见问题及解决方案

#### 1. 数据库连接失败

**症状**: 应用启动时报错 "ECONNREFUSED"

**解决方案**:
- 检查 MySQL 服务是否运行
- 验证 `.env` 文件中的数据库配置
- 确认数据库用户权限

```bash
# 测试数据库连接
mysql -h localhost -u root -p
```

#### 2. Redis 连接失败

**症状**: 队列操作失败或超时

**解决方案**:
- 检查 Redis 服务状态
- 验证 Redis 配置
- 检查防火墙设置

```bash
# 测试 Redis 连接
redis-cli -h localhost -p 6379 ping
```

#### 3. Milvus 服务不可用

**症状**: 推荐系统 API 返回错误

**解决方案**:
- 检查 data_archiver 微服务状态
- 验证 Milvus 服务运行状态
- 检查微服务间网络连接

```bash
# 测试 data_archiver 服务
curl http://localhost:8002/health
```

#### 4. 队列积压

**症状**: 任务处理缓慢

**解决方案**:
- 检查 Python AI 微服务状态
- 查看微服务日志
- 增加微服务实例数量

```bash
# 查看队列状态
curl "http://localhost:7001/api/task/queue-status"
```

---

## 📋 环境依赖检查清单

运行前请确保以下服务已启动：

| 服务 | 端口 | 检查命令 |
|------|------|----------|
| **MySQL** | 3306 | `mysql -h localhost -u root -p` |
| **Redis** | 6379 | `redis-cli ping` |
| **Milvus** | 19530 | `curl http://localhost:19530/health` |
| **Video Splitter** | 8000 | `curl http://localhost:8000/health` |
| **Vision Analyzer** | 8001 | `curl http://localhost:8001/health` |
| **Data Archiver** | 8002 | `curl http://localhost:8002/health` |

---

## 📚 参考资源

- [MidwayJS 官方文档](https://midwayjs.org/)
- [TypeORM 文档](https://typeorm.io/)
- [Milvus 文档](https://milvus.io/docs/)
- [Redis 文档](https://redis.io/documentation)

---

**文档版本**: 1.0.0  
**最后更新**: 2024-01-01  
**维护者**: Librarian 开发团队