"""
Video Splitter Redis Consumer
监听 Redis 队列，异步处理视频切分任务
"""

import os
import json
import time
from pathlib import Path
import redis
from dotenv import load_dotenv

from core import VideoProcessor

# 加载环境变量
load_dotenv()

# Redis 配置
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)
REDIS_DB = int(os.getenv("REDIS_DB", 0))

# 队列名称
QUEUE_VIDEO_SPLIT = "queue:video:split"
QUEUE_VISION_ANALYZE = "queue:vision:analyze"

# 输出根目录
OUTPUT_ROOT = os.getenv("OUTPUT_ROOT", "/data/processed/frames")


def process_video_task(task_data: dict):
    """
    处理单个视频切分任务
    """
    print(f"[Worker] Processing task: {task_data}")

    try:
        # 解析任务
        media_id = task_data.get("media_id")
        file_path = task_data.get("file_path")
        threshold = task_data.get("threshold", 27.0)
        min_scene_len = task_data.get("min_scene_len", 1.0)

        if not file_path:
            print("[Worker] Error: file_path not found in task")
            return

        # 验证文件存在
        if not Path(file_path).exists():
            print(f"[Worker] Error: Video file not found: {file_path}")
            return

        # 设置输出目录
        video_name = Path(file_path).stem
        output_dir = str(Path(OUTPUT_ROOT) / str(media_id))

        # 1. 场景切分 + 关键帧提取
        processor = VideoProcessor(output_dir)
        scenes = processor.detect_scenes(file_path, threshold)
        valid_scenes = [(s, e) for s, e in scenes if (e - s) >= min_scene_len]
        saved_files = processor.extract_keyframes(file_path, valid_scenes)

        print(
            f"[Worker] Extracted {len(saved_files)} frames from {len(valid_scenes)} scenes"
        )

        # 2. 发送到下一个队列（vision_analyzer）
        next_task = {
            "media_id": media_id,
            "frames": saved_files,
            "original_video": file_path,
        }

        # 使用 Redis rpush 发送到下一个队列
        redis_client = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            password=REDIS_PASSWORD,
            db=REDIS_DB,
            decode_responses=True,
        )
        redis_client.rpush(QUEUE_VISION_ANALYZE, json.dumps(next_task))
        redis_client.close()

        print(f"[Worker] Task completed and forwarded to vision_analyzer")

    except Exception as e:
        print(f"[Worker] Error processing task: {e}")
        # 这里可以添加错误处理逻辑，例如重试或记录到错误队列


def start_consumer():
    """启动消费者"""
    print(f"[Consumer] Starting Video Splitter Consumer...")
    print(f"[Consumer] Connecting to Redis at {REDIS_HOST}:{REDIS_PORT}")
    print(f"[Consumer] Listening on queue: {QUEUE_VIDEO_SPLIT}")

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
            _, message = r.blpop(QUEUE_VIDEO_SPLIT, timeout=5)

            if message:
                # 解析任务
                task_data = json.loads(message)

                # 处理任务
                process_video_task(task_data)

        except redis.exceptions.ConnectionError:
            print("[Consumer] Redis connection lost, reconnecting...")
            time.sleep(5)
        except Exception as e:
            print(f"[Consumer] Error: {e}")
            time.sleep(1)


if __name__ == "__main__":
    start_consumer()
