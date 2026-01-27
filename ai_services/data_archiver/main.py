import typer
from pathlib import Path
from core import VectorIndexer, MySQLArchiver
import json
from tqdm import tqdm
import os

app = typer.Typer()


@app.command()
def init(
    milvus_host: str = typer.Option("localhost", help="Milvus host"),
    milvus_port: int = typer.Option(19530, help="Milvus port"),
    mysql_url: str = typer.Option(None, help="MySQL connection URL"),
):
    """
    Initialize Milvus collections and MySQL tables.
    """
    typer.echo("Initializing databases...")

    # 初始化 Milvus
    indexer = VectorIndexer(milvus_host, milvus_port)
    indexer.init_collections()

    # 初始化 MySQL (如果提供了 URL)
    if mysql_url:
        archiver = MySQLArchiver(mysql_url)
        archiver.init_tables()

    typer.echo("✅ Initialization complete!")


@app.command()
def archive(
    input_json: Path = typer.Option(
        ..., "--input", "-i", help="Input JSON file from vision_analyzer"
    ),
    milvus_host: str = typer.Option("localhost", help="Milvus host"),
    milvus_port: int = typer.Option(19530, help="Milvus port"),
    media_id: int = typer.Option(None, help="Media ID for association"),
):
    """
    Archive analysis results to Milvus.
    """
    typer.echo(f"Reading JSON from {input_json}...")

    # 读取分析结果
    with open(input_json, "r", encoding="utf-8") as f:
        results = json.load(f)

    typer.echo(f"Found {len(results)} image analysis results")

    # 初始化向量索引器
    indexer = VectorIndexer(milvus_host, milvus_port)

    # 准备批量数据
    global_data = []
    body_roi_data = []
    fashion_data = []

    # 分配 ID (简单递增)
    frame_id_base = int(time.time() * 1000)

    for i, result in enumerate(tqdm(results, desc="Archiving results")):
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

        # 3. 服装/物体特征 (从 objects 提取)
        if "objects" in result:
            for obj in result["objects"]:
                # 这里简化处理，实际可能需要额外的 embedding
                # 暂时不插入 fashion data，因为 vision_analyzer 输出中 objects 没有 embedding
                pass

    # 批量插入 Milvus
    stats = {}

    if global_data:
        count = indexer.insert_global_vectors(global_data)
        stats["global_vectors"] = count
        typer.echo(f"✅ Inserted {count} global vectors")

    if body_roi_data:
        count = indexer.insert_body_rois(body_roi_data)
        stats["body_rois"] = count
        typer.echo(f"✅ Inserted {count} body ROI vectors")

    if fashion_data:
        count = indexer.insert_fashion_features(fashion_data)
        stats["fashion_features"] = count
        typer.echo(f"✅ Inserted {count} fashion feature vectors")

    # 输出统计
    typer.echo(f"\n📊 Archive Summary:")
    for key, value in stats.items():
        typer.echo(f"  {key}: {value}")


if __name__ == "__main__":
    import time  # 需要在这里导入

    app()
