"""
Vision Analyzer API Server
基于 FastAPI 的 HTTP 接口服务
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
import os

from core import ImageAnalyzer

app = FastAPI(
    title="Vision Analyzer API", description="AI 视觉特征提取服务", version="0.1.0"
)


class ImageAnalyzeRequest(BaseModel):
    image_path: str
    device: Optional[str] = "cuda"


class BatchAnalyzeRequest(BaseModel):
    image_paths: List[str]
    device: Optional[str] = "cuda"


class ImageAnalyzeResponse(BaseModel):
    success: bool
    image_path: str
    global_embedding: Optional[List[float]] = None
    rois: Optional[List[dict]] = None
    objects: Optional[List[dict]] = None


@app.get("/")
async def root():
    """根路径"""
    return {"service": "vision-analyzer", "status": "running", "version": "0.1.0"}


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/analyze", response_model=ImageAnalyzeResponse)
async def analyze_image(request: ImageAnalyzeRequest):
    """
    分析单张图片，提取视觉特征

    **请求体**:
    - image_path: 图片文件路径
    - device: 计算设备（可选，默认 cuda）

    **返回**:
    - global_embedding: 512 维 CLIP 向量
    - rois: 身体 ROI 列表（leg, chest, hip, torso）
    - objects: 检测到的物体列表
    """
    from pathlib import Path

    # 验证文件存在
    if not Path(request.image_path).exists():
        raise HTTPException(
            status_code=404, detail=f"Image file not found: {request.image_path}"
        )

    try:
        # 初始化分析器
        analyzer = ImageAnalyzer(device=request.device)

        # 分析图片
        result = analyzer.analyze_image(request.image_path)

        return ImageAnalyzeResponse(
            success=True,
            image_path=request.image_path,
            global_embedding=result.get("global_embedding"),
            rois=result.get("rois", []),
            objects=result.get("objects", []),
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


@app.post("/analyze_batch")
async def analyze_batch(request: BatchAnalyzeRequest):
    """
    批量分析多张图片

    **请求体**:
    - image_paths: 图片路径列表
    - device: 计算设备（可选，默认 cuda）

    **返回**:
    - results: 分析结果列表
    - total: 处理的总数
    - success_count: 成功数
    - error_count: 失败数
    """
    from pathlib import Path

    # 验证所有文件存在
    for img_path in request.image_paths:
        if not Path(img_path).exists():
            raise HTTPException(
                status_code=404, detail=f"Image file not found: {img_path}"
            )

    try:
        # 初始化分析器
        analyzer = ImageAnalyzer(device=request.device)

        # 批量分析
        results = analyzer.batch_analyze(request.image_paths)

        # 统计
        success_count = sum(1 for r in results if "error" not in r)
        error_count = len(results) - success_count

        return {
            "success": True,
            "total": len(results),
            "success_count": success_count,
            "error_count": error_count,
            "results": results,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch analysis error: {str(e)}")


@app.post("/analyze_async")
async def analyze_async(
    request: ImageAnalyzeRequest, background_tasks: BackgroundTasks
):
    """
    异步分析单张图片（后台任务）

    适用于耗时操作，立即返回任务信息
    """
    from pathlib import Path

    if not Path(request.image_path).exists():
        raise HTTPException(
            status_code=404, detail=f"Image file not found: {request.image_path}"
        )

    def analyze_task():
        try:
            analyzer = ImageAnalyzer(device=request.device)
            analyzer.analyze_image(request.image_path)
            print(f"Background analysis completed: {request.image_path}")
        except Exception as e:
            print(f"Background analysis failed: {e}")

    background_tasks.add_task(analyze_task)

    return {
        "success": True,
        "message": "Image analysis started in background",
        "image_path": request.image_path,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
