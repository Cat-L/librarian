"""
Vision Analyzer Core Module

================================================================================
HuggingFace 镜像源设置
================================================================================
使用国内镜像加速模型下载:
export HF_ENDPOINT=https://hf-mirror.com
================================================================================

使用的模块 (Libraries/Modules):
================================================================================
1. Transformers (HuggingFace)
   - 用途: 加载 CLIP/SigLIP 等视觉-语言模型
   - 核心类: CLIPModel, CLIPProcessor
   - 优势: 提供强大的全局视觉特征提取能力

2. Ultralytics (YOLOv8)
   - 用途: 物体检测、姿态估计
   - 核心类: YOLO
   - 优势: 高精度、快速的实时检测

3. PyTorch (torch)
   - 用途: 深度学习推理后端
   - 优势: 广泛的模型支持、成熟的生态

4. Pillow (PIL)
   - 用途: 图像加载和预处理
   - 优势: 灵活的图像操作

================================================================================
采用的方案 (Solution/Approach):
================================================================================
方案: CLIP 全局特征 + YOLOv8 局部检测 + Pose ROI 裁剪

选择理由:
1. 全局特征: CLIP (ViT-B/32 或 ViT-L/14)
   - 维度: 512 或 768
   - 参考: Milvus数据结构设计.md - visual_global collection
   - 优势: 理解图像语义，适合整体风格匹配

2. 局部特征: YOLOv8-Pose
   - 功能: 17 点人体姿态检测
   - 应用: 基于关键点定位身体部位 (腿、胸、臀、躯干)
   - 参考: 需求markdown.md - "人体解析 & ROI" 模块
   - 优势: 精确的身体部位定位

3. 物体检测: YOLOv8-Object
   - 功能: 检测服装、道具、场景元素
   - 输出: 边界框 + 类别 + 置信度
   - 参考: 需求markdown.md - "物体/着装/道具/场景检测"
   - 优势: 速度快，支持自定义类别

处理流程:
Input: 图片路径列表
  ↓
1. 加载 CLIP 模型 (首次加载后缓存)
  ↓
2. 对每张图片:
   a. 全局特征提取 (CLIP Embedding)
   b. YOLOv8 姿态检测 → 获取关键点
   c. 基于关键点裁剪 ROI (Legs, Chest, Hip, Torso)
   d. YOLOv8 物体检测 → 识别服装/道具
  ↓
3. 返回结构化数据 (JSON 格式):
   {
     "global_embedding": [float],
     "rois": [
       {"type": "leg", "embedding": [float], "bbox": [x,y,w,h]},
       ...
     ],
     "objects": [
       {"label": "dress", "confidence": 0.95, "bbox": [x,y,w,h]},
       ...
     ]
   }

性能特点:
- GPU 密集型: CLIP 和 YOLO 推理需要 GPU 加速
- 内存占用: 模型较大 (CLIP ~600MB, YOLO ~50MB)
- 批处理优化: 支持批量推理提高吞吐量

后续优化空间:
- 模型量化 (FP16/INT8) 减少内存和加速
- 模型蒸馏或轻量级模型替代
- 多进程/多 GPU 并行处理

================================================================================
"""

import os
import json

# 设置 HuggingFace 镜像源（如果未设置则使用 hf-mirror）
if "HF_ENDPOINT" not in os.environ:
    os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import numpy as np
from PIL import Image
import torch
from transformers import CLIPModel, CLIPProcessor
from ultralytics import YOLO


class ImageAnalyzer:
    """视觉特征提取和分析器"""

    def __init__(self, device: str = "cuda" if torch.cuda.is_available() else "cpu"):
        """
        初始化分析器
        :param device: 计算设备 ('cuda' 或 'cpu')
        """
        self.device = device
        self.clip_model = None
        self.clip_processor = None
        self.yolo_pose = None
        self.yolo_object = None

        # ROI 类型枚举 (对应 Milvus 设计文档)
        self.roi_types = {"full": 0, "leg": 1, "chest": 2, "hip": 3, "torso": 4}

    def load_models(self):
        """延迟加载模型 (避免启动时占用大量内存)"""
        print(f"Loading models on device: {self.device}")

        # 加载 CLIP 模型 (全局特征)
        print("Loading CLIP model...")
        self.clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(
            self.device
        )
        self.clip_processor = CLIPProcessor.from_pretrained(
            "openai/clip-vit-base-patch32"
        )

        # 加载 YOLOv8 Pose 模型 (身体关键点)
        print("Loading YOLOv8-Pose model...")
        self.yolo_pose = YOLO("yolov8n-pose.pt")  # nano 版本，速度快

        # 加载 YOLOv8 Object 模型 (物体检测)
        print("Loading YOLOv8-Object model...")
        self.yolo_object = YOLO("yolov8n.pt")  # nano 版本

        print("All models loaded successfully!")

    def get_global_embedding(self, image_path: str) -> np.ndarray:
        """
        使用 CLIP 提取全局图像特征
        :param image_path: 图片路径
        :return: 512 维向量 (float32)
        """
        if self.clip_model is None:
            self.load_models()

        image = Image.open(image_path).convert("RGB")
        inputs = self.clip_processor(images=image, return_tensors="pt").to(self.device)

        with torch.no_grad():
            image_features = self.clip_model.get_image_features(**inputs)

        # 归一化并转为 numpy
        embedding = image_features / image_features.norm(dim=-1, keepdim=True)
        return embedding.squeeze().cpu().numpy().astype(np.float32)

    def detect_body_rois(self, image_path: str) -> List[Dict]:
        """
        检测身体关键点并裁剪 ROI 区域
        :param image_path: 图片路径
        :return: ROI 列表 [{"type": "leg", "bbox": [x,y,w,h], "embedding": [...]}, ...]
        """
        if self.yolo_pose is None:
            self.load_models()

        # 推理
        results = self.yolo_pose(image_path)

        rois = []

        for result in results:
            if result.keypoints is not None:
                # YOLOv8 Pose 输出 17 个关键点
                # 关键点顺序参考: https://docs.ultralytics.com/models/yolov8/#pose-estimation
                keypoints = result.keypoints.xy.cpu().numpy()[0]  # (17, 2)

                # 定义身体部位的关键点索引
                # 参考人体解剖: 0=nose, 5=left_shoulder, 6=right_shoulder,
                # 11=left_hip, 12=right_hip, 13=left_knee, 14=right_knee

                # 躯干 (shoulders 到 hips)
                torso_y_coords = keypoints[[5, 6, 11, 12], 1]
                torso_x_coords = keypoints[[5, 6, 11, 12], 0]
                torso_bbox = [
                    int(torso_x_coords.min()),
                    int(torso_y_coords.min()),
                    int(torso_x_coords.max() - torso_x_coords.min()),
                    int(torso_y_coords.max() - torso_y_coords.min()),
                ]

                # 腿部 (hips 到 knees)
                leg_y_coords = keypoints[[11, 12, 13, 14], 1]
                leg_x_coords = keypoints[[11, 12, 13, 14], 0]
                leg_bbox = [
                    int(leg_x_coords.min()),
                    int(leg_y_coords.min()),
                    int(leg_x_coords.max() - leg_x_coords.min()),
                    int(leg_y_coords.max() - leg_y_coords.min()),
                ]

                # 臀部 (hips)
                hip_y_coords = keypoints[[11, 12], 1]
                hip_x_coords = keypoints[[11, 12], 0]
                hip_bbox = [
                    int(hip_x_coords.min()),
                    int(hip_y_coords.min()),
                    int(hip_x_coords.max() - hip_x_coords.min()),
                    int(hip_y_coords.max() - hip_y_coords.min()),
                ]

                # 胸部 (shoulders 到 chest)
                chest_y_coords = keypoints[[5, 6], 1]
                chest_x_coords = keypoints[[5, 6], 0]
                # 估算胸部在肩膀下方约 30% 的位置
                chest_bottom = int((keypoints[5, 1] + keypoints[11, 1]) / 3)
                chest_bbox = [
                    int(chest_x_coords.min()),
                    int(chest_y_coords.min()),
                    int(chest_x_coords.max() - chest_x_coords.min()),
                    int(chest_bottom - chest_y_coords.min()),
                ]

                # 提取每个 ROI 的 embedding
                image = Image.open(image_path).convert("RGB")

                for roi_name, bbox in [
                    ("torso", torso_bbox),
                    ("leg", leg_bbox),
                    ("hip", hip_bbox),
                    ("chest", chest_bbox),
                ]:
                    # 确保 bbox 有效
                    if bbox[2] > 0 and bbox[3] > 0:
                        roi_image = image.crop(bbox)

                        # 为 ROI 提取 embedding (使用 CLIP)
                        roi_embedding = self._extract_embedding_from_pil(roi_image)

                        rois.append(
                            {
                                "type": roi_name,
                                "roi_type": self.roi_types[roi_name],
                                "bbox": bbox,
                                "embedding": roi_embedding.tolist(),
                            }
                        )

        return rois

    def detect_objects(self, image_path: str) -> List[Dict]:
        """
        检测物体 (服装、道具、场景元素)
        :param image_path: 图片路径
        :return: 物体列表 [{"label": "person", "confidence": 0.95, "bbox": [x,y,w,h]}, ...]
        """
        if self.yolo_object is None:
            self.load_models()

        results = self.yolo_object(image_path)

        objects = []

        for result in results:
            boxes = result.boxes
            for box in boxes:
                label_id = int(box.cls[0])
                confidence = float(box.conf[0])
                bbox = box.xyxy[0].cpu().numpy().astype(int)

                # COCO 数据集类别名称 (YOLO 默认)
                coco_classes = [
                    "person",
                    "bicycle",
                    "car",
                    "motorcycle",
                    "airplane",
                    "bus",
                    "train",
                    "truck",
                    "boat",
                    "traffic light",
                    "fire hydrant",
                    "stop sign",
                    "parking meter",
                    "bench",
                    "bird",
                    "cat",
                    "dog",
                    "horse",
                    "sheep",
                    "cow",
                    "elephant",
                    "bear",
                    "zebra",
                    "giraffe",
                    "backpack",
                    "umbrella",
                    "handbag",
                    "tie",
                    "suitcase",
                    "frisbee",
                    "skis",
                    "snowboard",
                    "sports ball",
                    "kite",
                    "baseball bat",
                    "baseball glove",
                    "skateboard",
                    "surfboard",
                    "tennis racket",
                    "bottle",
                    "wine glass",
                    "cup",
                    "fork",
                    "knife",
                    "spoon",
                    "bowl",
                    "banana",
                    "apple",
                    "sandwich",
                    "orange",
                    "broccoli",
                    "carrot",
                    "hot dog",
                    "pizza",
                    "donut",
                    "cake",
                    "chair",
                    "couch",
                    "potted plant",
                    "bed",
                    "dining table",
                    "toilet",
                    "tv",
                    "laptop",
                    "mouse",
                    "remote",
                    "keyboard",
                    "cell phone",
                    "microwave",
                    "oven",
                    "toaster",
                    "sink",
                    "refrigerator",
                    "book",
                    "clock",
                    "vase",
                    "scissors",
                    "teddy bear",
                    "hair drier",
                    "toothbrush",
                ]

                objects.append(
                    {
                        "label": coco_classes[label_id],
                        "confidence": confidence,
                        "bbox": [
                            bbox[0],
                            bbox[1],
                            bbox[2] - bbox[0],
                            bbox[3] - bbox[1],
                        ],
                    }
                )

        return objects

    def _extract_embedding_from_pil(self, image: Image.Image) -> np.ndarray:
        """从 PIL Image 提取 CLIP embedding"""
        inputs = self.clip_processor(images=image, return_tensors="pt").to(self.device)

        with torch.no_grad():
            image_features = self.clip_model.get_image_features(**inputs)

        embedding = image_features / image_features.norm(dim=-1, keepdim=True)
        return embedding.squeeze().cpu().numpy().astype(np.float32)

    def analyze_image(self, image_path: str) -> Dict:
        """
        完整分析单张图片
        :param image_path: 图片路径
        :return: 分析结果 JSON
        """
        print(f"Analyzing: {image_path}")

        result = {
            "image_path": str(image_path),
            "global_embedding": self.get_global_embedding(image_path).tolist(),
            "rois": self.detect_body_rois(image_path),
            "objects": self.detect_objects(image_path),
        }

        return result

    def batch_analyze(self, image_paths: List[str]) -> List[Dict]:
        """
        批量分析多张图片
        :param image_paths: 图片路径列表
        :return: 分析结果列表
        """
        results = []

        for img_path in image_paths:
            try:
                result = self.analyze_image(img_path)
                results.append(result)
            except Exception as e:
                print(f"Error analyzing {img_path}: {e}")
                results.append({"image_path": str(img_path), "error": str(e)})

        return results
