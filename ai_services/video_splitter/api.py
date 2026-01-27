"""
Video Splitter API Server
基于 FastAPI 的 HTTP 接口服务
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from pathlib import Path
from typing import Optional
import os

from core import VideoProcessor

app = FastAPI(
    title="Video Splitter API",
    description="视频场景切分和关键帧提取服务",
    version="0.1.0",
)


class VideoSplitRequest(BaseModel):
    file_path: str
    output_dir: Optional[str] = None
    threshold: Optional[float] = 27.0
    min_scene_len: Optional[float] = 1.0


class VideoSplitResponse(BaseModel):
    success: bool
    message: str
    frame_count: Optional[int] = None
    scene_count: Optional[int] = None
    output_dir: Optional[str] = None


@app.get("/")
async def root():
    """根路径"""
    return {"service": "video-splitter", "status": "running", "version": "0.1.0"}


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/split", response_model=VideoSplitResponse)
async def split_video(request: VideoSplitRequest):
    """
    处理视频：场景切分 + 关键帧提取

    **请求体**:
    - file_path: 视频文件路径
    - output_dir: 输出目录（可选，默认为 {file_path}_frames）
    - threshold: 场景检测阈值（可选，默认 27.0）
    - min_scene_len: 最小场景长度（可选，默认 1.0）

    **返回**:
    - success: 是否成功
    - frame_count: 提取的帧数
    - scene_count: 检测到的场景数
    - output_dir: 输出目录
    """
    # 验证文件存在
    if not Path(request.file_path).exists():
        raise HTTPException(
            status_code=404, detail=f"Video file not found: {request.file_path}"
        )

    # 设置输出目录
    if request.output_dir is None:
        video_name = Path(request.file_path).stem
        output_dir = str(Path(request.file_path).parent / f"{video_name}_frames")
    else:
        output_dir = request.output_dir

    try:
        # 初始化处理器
        processor = VideoProcessor(output_dir)

        # 1. 检测场景
        scenes = processor.detect_scenes(request.file_path, request.threshold)

        # 2. 过滤过短场景
        valid_scenes = [
            (start, end)
            for start, end in scenes
            if (end - start) >= request.min_scene_len
        ]

        # 3. 提取关键帧
        saved_files = processor.extract_keyframes(request.file_path, valid_scenes)

        return VideoSplitResponse(
            success=True,
            message="Video processed successfully",
            frame_count=len(saved_files),
            scene_count=len(valid_scenes),
            output_dir=output_dir,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")


@app.post("/split_async")
async def split_video_async(
    request: VideoSplitRequest, background_tasks: BackgroundTasks
):
    """
    异步处理视频（后台任务）

    适用于大视频处理，立即返回任务 ID
    """
    if not Path(request.file_path).exists():
        raise HTTPException(
            status_code=404, detail=f"Video file not found: {request.file_path}"
        )

    def process_task():
        try:
            output_dir = request.output_dir or str(
                Path(request.file_path).parent
                / f"{Path(request.file_path).stem}_frames"
            )
            processor = VideoProcessor(output_dir)
            scenes = processor.detect_scenes(request.file_path, request.threshold)
            valid_scenes = [
                (s, e) for s, e in scenes if (e - s) >= request.min_scene_len
            ]
            processor.extract_keyframes(request.file_path, valid_scenes)
            print(f"Background task completed: {request.file_path}")
        except Exception as e:
            print(f"Background task failed: {e}")

    background_tasks.add_task(process_task)

    return {
        "success": True,
        "message": "Video processing started in background",
        "file_path": request.file_path,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
