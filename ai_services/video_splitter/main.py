import typer
from pathlib import Path
from core import VideoProcessor
import time

app = typer.Typer()

@app.command()
def process(
    input_path: Path = typer.Option(..., "--input", "-i", exists=True, help="Path to input video file"),
    output_dir: Path = typer.Option(..., "--output", "-o", help="Directory to save extracted frames"),
    threshold: float = typer.Option(27.0, help="Scene detection threshold (lower = more sensitive)"),
    min_scene_len: float = typer.Option(1.0, help="Minimum scene length in seconds to extract frame")
):
    """
    Split video into scenes and extract keyframes.
    """
    start_time = time.time()
    typer.echo(f"Processing video: {input_path}")
    
    processor = VideoProcessor(str(output_dir))
    
    # 1. Detect Scenes
    typer.echo("Detecting scenes...")
    scenes = processor.detect_scenes(str(input_path), threshold)
    typer.echo(f"Found {len(scenes)} scenes.")
    
    # 2. Extract Frames
    typer.echo("Extracting keyframes...")
    saved_files = processor.extract_keyframes(str(input_path), scenes)
    
    elapsed = time.time() - start_time
    typer.echo(f"Done! Extracted {len(saved_files)} frames in {elapsed:.2f}s.")
    typer.echo(f"Output saved to: {output_dir}")

if __name__ == "__main__":
    app()
