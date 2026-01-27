"""
Vision Analyzer Redis Consumer
监听 Redis 队列，异步处理图片分析任务
"""

import os
import json
import time
from pathlib import Path
import redis
from dotenv import load_dotenv

from core import ImageAnalyzer

# 加载环境变量
load_dotenv()

# Redis 配置
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)
REDIS_DB = int(os.getenv("REDIS_DB", 0))

# 队列名称
QUEUE_VISION_ANALYZE = "queue:vision:analyze"
QUEUE_DATA_ARCHIVE = "queue:data:archive"

# 设备配置
DEVICE = os.getenv(
    "DEVICE", "cuda" if "cuda" in os.getenv("DEVICE", "").lower() else "cpu"
)


def process_analyze_task(task_data: dict):
    """
    处理单个图片分析任务
    """
    print(f"[Worker] Processing task: {task_data}")

    try:
        # 解析任务
        media_id = task_data.get("media_id")
        frames = task_data.get("frames", [])
        original_video = task_data.get("original_video")

        if not frames:
            print("[Worker] Error: No frames in task")
            return

        # 初始化分析器
        analyzer = ImageAnalyzer(device=DEVICE)

        # 批量分析所有帧
        print(f"[Worker] Analyzing {len(frames)} frames...")
        results = analyzer.batch_analyze(frames)

        print(f"[Worker] Analysis completed for {len(results)} frames")

        # 2. 发送到下一个队列（data_archiver）
        next_task = {
            "media_id": media_id,
            "results": results,
            "original_video": original_video,
            "frame_count": len(frames),
        }

        # 使用 Redis rpush 发送到下一个队列
        redis_client = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            password=REDIS_PASSWORD,
            db=REDIS_DB,
            decode_responses=True,
        )
        redis_client.rpush(QUEUE_DATA_ARCHIVE, json.dumps(next_task))
        redis_client.close()

        print(f"[Worker] Task completed and forwarded to data_archiver")

    except Exception as e:
        print(f"[Worker] Error processing task: {e}")
        # 这里可以添加错误处理逻辑


def start_consumer():
    """启动消费者"""
    print(f"[Consumer] Starting Vision Analyzer Consumer...")
    print(f"[Consumer] Device: {DEVICE}")
    print(f"[Consumer] Connecting to Redis at {REDIS_HOST}:{REDIS_PORT}")
    print(f"[Consumer] Listening on queue: {QUEUE_VISION_ANALYZE}")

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
            _, message = r.blpop(QUEUE_VISION_ANALYZE, timeout=5)

            if message:
                # 解析任务
                task_data = json.loads(message)

                # 处理任务
                process_analyze_task(task_data)

        except redis.exceptions.ConnectionError:
            print("[Consumer] Redis connection lost, reconnecting...")
            time.sleep(5)
        except Exception as e:
            print(f"[Consumer] Error: {e}")
            time.sleep(1)


if __name__ == "__main__":
    start_consumer()
