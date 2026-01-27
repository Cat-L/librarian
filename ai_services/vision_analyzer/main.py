import typer
from pathlib import Path
from core import ImageAnalyzer
import json
from tqdm import tqdm

app = typer.Typer()

@app.command()
def analyze(
    input_dir: Path = typer.Option(..., "--input", "-i", help="Directory containing images to analyze"),
    output_json: Path = typer.Option(..., "--output", "-o", help="Output JSON file path"),
    device: str = typer.Option("cuda", help="Device to use (cuda/cpu)")
):
    """
    Analyze images and extract visual features.
    """
    typer.echo(f"Starting analysis on {device}...")

    # 收集所有图片文件
    image_extensions = {".jpg", ".jpeg", ".png", ".bmp"}
    image_paths = [p for p in input_dir.rglob("*") if p.suffix.lower() in image_extensions]

    if not image_paths:
        typer.echo(f"No images found in {input_dir}")
        return

    typer.echo(f"Found {len(image_paths)} images")

    # 初始化分析器
    analyzer = ImageAnalyzer(device=device)

    # 批量分析
    results = []
    for img_path in tqdm(image_paths, desc="Processing images"):
        result = analyzer.analyze_image(str(img_path))
        results.append(result)

    # 保存结果
    output_json.parent.mkdir(parents=True, exist_ok=True)
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    typer.echo(f"Done! Results saved to {output_json}")

if __name__ == "__main__":
    app()
