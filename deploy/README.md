# Infrastructure Deployment

## 📌 角色定位
负责整个系统的**运行环境编排**。使用 Docker Compose 将 Node.js 后端、Python Worker、数据库和消息队列连接在一起。

## 📦 核心服务清单

| 服务名 | 镜像/技术 | 端口 | 作用 |
| :--- | :--- | :--- | :--- |
| **backend** | node:18-alpine | 7001 | MidwayJS 核心后端 API |
| **ai_worker** | python:3.9-slim | - | Python 异步任务处理 (无对外端口) |
| **mysql** | mysql:8.0 | 3306 | 存储视频元数据、任务状态、用户信息 |
| **redis** | redis:alpine | 6379 | 消息队列 Broker，缓存 |
| **milvus** | milvusdb/milvus | 19530 | 向量数据库，存储 Embedding |
| **etcd** | quay.io/coreos/etcd | 2379 | Milvus 依赖组件 |
| **minio** | minio/minio | 9000 | (可选) 对象存储，替代本地文件系统 |

## 🔧 关键配置说明

### 数据挂载 (Volumes)
为了实现 **零拷贝** 的高效处理，`backend` 和 `ai_worker` 必须挂载同一个宿主机目录：

```yaml
services:
  backend:
    volumes:
      - ./data:/data  # 宿主机路径:容器内路径
  
  ai_worker:
    volumes:
      - ./data:/data  # 必须保持一致
```

### 环境变量 (.env)
所有服务共享一份 `.env` 配置，确保连接地址一致：
```ini
MYSQL_HOST=mysql
REDIS_HOST=redis
MILVUS_HOST=milvus
NAS_ROOT=/data
```

## 🚀 启动命令
```bash
docker-compose up -d
```
