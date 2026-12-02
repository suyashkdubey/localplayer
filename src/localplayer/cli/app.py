import typer
from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TaskProgressColumn,
    TimeRemainingColumn
)

from localplayer.core.database import DatabaseManager
from localplayer.core.paths import ensure_user_config
from localplayer.core.downloader import download_video
from localplayer.core.logger import setup_logger

app = typer.Typer(
    name="localplayer",
    help="Offline-first media vault with instant transcript search",
    no_args_is_help=True
)

console = Console()

def _get_db() -> DatabaseManager:
    ensure_user_config(return_a_value=False)
    return DatabaseManager()

@app.command()
def add(
    url: str = typer.Argument(..., help="Youtube video URL to download and index"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed logs"),
) -> None:
    """Download a video, extract transcripts, and save it to your local vault."""
    logger = setup_logger(console_logger_verbose=verbose, file_logger_verbose=True)
    logger.debug("CLI(app) | Starting download for video | URL=%s", url)

    def _on_progress(stage: str, pct: float | None) -> None:
        if pct is None:
            progress.update(task_id, description=stage, total=None)
        else:
            progress.update(task_id, description=stage, total=100.0, completed=pct)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), BarColumn(), TaskProgressColumn(), TimeRemainingColumn(), transient=True) as progress:
        task_id = progress.add_task("Fetching metadata...", total=None)
        record = download_video(url, _get_db(), on_progress=_on_progress)

    console.print(f"[green]✓ Saved Successfully:[/green] {record.title} ({record.video_id})")
    logger.debug("CLI(app) | Successfully downloaded video | VIDEO_TITLE=%s | VIDEO_ID=%s", record.title, record.video_id)