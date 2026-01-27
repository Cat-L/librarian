"""
Video Splitter Core Module

================================================================================
使用的模块 (Libraries/Modules):
================================================================================
1. PySceneDetect (scenedetect)
   - 用途: 场景检测 (Scene Detection)
   - 核心类: ContentDetector
   - 优势: 基于内容变化智能检测场景切换点，比固定时间切分更准确

2. OpenCV (cv2)
   - 用途: 视频解码和帧提取
   - 核心类: VideoCapture
   - 说明: 使用 headless 版本 (无 GUI)，适合服务器环境

================================================================================
采用的方案 (Solution/Approach):
================================================================================
方案: PySceneDetect + OpenCV (非纯 FFmpeg)

选择理由:
1. 场景感知: PySceneDetect 通过分析帧间差异检测场景，能捕捉内容变化
   - 对比 FFmpeg: FFmpeg 基于固定时间或简单阈值，无法理解语义变化

2. 灵活性: Python API 提供精细控制
   - 可自定义检测阈值、最小场景长度
   - 支持多种抽样策略 (中间帧/开始帧)

3. 架构一致性: 符合项目设计文档
   - 参考文档: 技术架构_Midway_Python.md
   - 参考: gpt初版方案.md - "视频抽帧/图片处理模块"

处理流程:
Input: 视频文件路径
  ↓
1. PySceneDetect.ContentDetector 检测场景切换点
  ↓
2. 获取场景列表 [(start_sec, end_sec), ...]
  ↓
3. OpenCV 逐场景定位并提取关键帧 (默认场景中间帧)
  ↓
4. 保存为 JPG 格式到输出目录

性能特点:
- CPU 密集型: 视频解码消耗大量 CPU
- 准确性高: 基于内容的场景检测，比时间切分更智能
- 后续优化空间: 大规模处理时可结合 FFmpeg 预处理

================================================================================
"""

import os
import cv2
import numpy as np
from scenedetect import open_video, SceneManager, split_video_ffmpeg
from scenedetect.detectors import ContentDetector
from scenedetect.scene_manager import save_images
from typing import List, Tuple, Optional
from pathlib import Path


class VideoProcessor:
    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def detect_scenes(
        self, video_path: str, threshold: float = 27.0
    ) -> List[Tuple[float, float]]:
        """
        使用 PySceneDetect 检测场景变化
        :param video_path: 视频路径
        :param threshold: 变化阈值
        :return: 场景列表 [(start_sec, end_sec), ...]
        """
        video = open_video(video_path)
        scene_manager = SceneManager()
        scene_manager.add_detector(ContentDetector(threshold=threshold))

        # 优化：对于非常长的视频，可能需要分段处理或降采样，这里暂且全量处理
        scene_manager.detect_scenes(video, show_progress=True)

        scene_list = scene_manager.get_scene_list()

        # 转换为秒
        scenes_in_seconds = []
        for scene in scene_list:
            start, end = scene
            scenes_in_seconds.append((start.get_seconds(), end.get_seconds()))

        return scenes_in_seconds

    def extract_keyframes(
        self,
        video_path: str,
        scenes: List[Tuple[float, float]],
        sample_method: str = "middle",
    ) -> List[str]:
        """
        从每个场景中抽取关键帧
        :param video_path: 视频路径
        :param scenes: 场景列表 (seconds)
        :param sample_method: 'middle' (中间帧) or 'start' (开始帧)
        :return: 保存的图片路径列表
        """
        saved_files = []
        cap = cv2.VideoCapture(video_path)

        if not cap.isOpened():
            raise ValueError(f"无法打开视频: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        video_name = Path(video_path).stem

        print(f"开始处理视频: {video_name}, FPS: {fps}, 总帧数: {total_frames}")

        for i, (start_sec, end_sec) in enumerate(scenes):
            duration = end_sec - start_sec

            # 过滤过短的场景 (< 1秒)
            if duration < 1.0:
                continue

            # 计算目标时间点
            if sample_method == "middle":
                target_sec = start_sec + (duration / 2)
            else:
                target_sec = start_sec

            target_frame_no = int(target_sec * fps)

            # 跳转并读取
            cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame_no)
            ret, frame = cap.read()

            if ret:
                # 构造文件名: video_scene_idx_timestamp.jpg
                filename = f"{video_name}_s{i:04d}_{int(target_sec * 1000)}ms.jpg"
                save_path = self.output_dir / filename

                # 写入
                cv2.imwrite(str(save_path), frame)
                saved_files.append(str(save_path))
            else:
                print(f"Warning: 无法读取帧 at {target_sec}s")

        cap.release()
        return saved_files
