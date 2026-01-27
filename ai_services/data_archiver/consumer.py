"""
Data Archiver Redis Consumer
监听 Redis 队列，异步处理数据归档任务
"""

import os
import json
import time
import redis
from dotenv import load_dotenv

from core import VectorIndexer

# 加载环境变量
load_dotenv()

# Redis 配置
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)
REDIS_DB = int(os.getenv("REDIS_DB", 0))

# 队列名称
QUEUE_DATA_ARCHIVE = "queue:data:archive"


def process_archive_task(task_data: dict):
    """
    处理单个数据归档任务
    """
    print(f"[Worker] Processing task: {task_data}")

    try:
        # 解析任务
        media_id = task_data.get("media_id")
        results = task_data.get("results", [])
        frame_count = task_data.get("frame_count", 0)

        if not results:
            print("[Worker] Error: No results in task")
            return

        # 初始化向量索引器
        indexer = VectorIndexer(
            milvus_host=os.getenv("MILVUS_HOST", "localhost"),
            milvus_port=int(os.getenv("MILVUS_PORT", 19530)),
        )

        # 准备批量数据
        global_data = []
        body_roi_data = []

        # 分配 ID
        import time as time_module

        frame_id_base = int(time_module.time() * 1000)

        for i, result in enumerate(results):
            frame_id = frame_id_base + i

            # 1. 全局特征
            if "global_embedding" in result:
                global_data.append(
                    {
                        "frame_id": frame_id,
                        "media_id": media_id or 0,
                        "timestamp": 0.0,
                        "embedding": result["global_embedding"],
                        "nsfw_score": 0.0,
                        "media_type": 0,
                    }
                )

            # 2. 身体 ROI 特征
            if "rois" in result:
                for roi in result["rois"]:
                    roi_data = {
                        "roi_id": int(f"{frame_id}{roi['roi_type']}{len(roi_data)}"),
                        "frame_id": frame_id,
                        "roi_type": roi["roi_type"],
                        "embedding": roi["embedding"],
                        "aspect_ratio": 0.0,
                        "visibility": 1.0,
                    }
                    body_roi_data.append(roi_data)

        # 批量插入 Milvus
        stats = {}

        if global_data:
            count = indexer.insert_global_vectors(global_data)
            stats["global_vectors"] = count
            print(f"[Worker] Inserted {count} global vectors")

        if body_roi_data:
            count = indexer.insert_body_rois(body_roi_data)
            stats["body_rois"] = count
            print(f"[Worker] Inserted {count} body ROI vectors")

        print(f"[Worker] Archive completed: media_id={media_id}, frames={frame_count}")

        # 这里可以更新 MySQL 的 media 状态为 COMPLETED
        # 或者发送完成通知到另一个队列

    except Exception as e:
        print(f"[Worker] Error processing task: {e}")
        # 这里可以添加错误处理逻辑


def start_consumer():
    """启动消费者"""
    print(f"[Consumer] Starting Data Archiver Consumer...")
    print(f"[Consumer] Connecting to Redis at {REDIS_HOST}:{REDIS_PORT}")
    print(f"[Consumer] Listening on queue: {QUEUE_DATA_ARCHIVE}")

    # 创建 Redis 客户端
    r = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        password=REDIS_PASSWORD,
        db=REDIS_DB,
        decode_responses=True,
    )

    while True:
        try:
            # 阻塞式获取任务
            _, message = r.blpop(QUEUE_DATA_ARCHIVE, timeout=5)

            if message:
                # 解析任务
                task_data = json.loads(message)

                # 处理任务
                process_archive_task(task_data)

        except redis.exceptions.ConnectionError:
            print("[Consumer] Redis connection lost, reconnecting...")
            time.sleep(5)
        except Exception as e:
            print(f"[Consumer] Error: {e}")
            time.sleep(1)


if __name__ == "__main__":
    start_consumer()
