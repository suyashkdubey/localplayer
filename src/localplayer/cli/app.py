# ----- Imports ----- #
import os
import sys
import math
import time
import typer
import shutil
import logging
import subprocess
import webbrowser
import send2trash
from pathlib import Path
from textual import on
from textual.app import App, ComposeResult
from textual.widgets import MarkdownViewer, Footer, Markdown
from rich.console import Console
from rich.text import Text
from rich.rule import Rule
from rich.table import Table
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    ProgressColumn,
    Task,
    TaskProgressColumn,
    TimeRemainingColumn
)

from localplayer.core.database import DatabaseManager
from localplayer.core.paths import ensure_user_config, get_logs_dir, get_downloads_path
from localplayer.core.downloader import download_video
from localplayer.core.logger import setup_logger
from localplayer.core.models import VideoRecord, VideoStatus
from localplayer.core.exceptions import VideoNotFoundError
from localplayer.core.resolver import resolve_video
from localplayer.core.updater import check_for_update

# ----- Main Code ----- #
app = typer.Typer(
    name="localplayer",
    help="Offline-first media vault with instant transcript search",
    no_args_is_help=True
)

console = Console()
logger = logging.getLogger(__name__)

# ----- Visual Improvements ----- #
class SilverWaveColumn(ProgressColumn):
    """Renders task.description with a smooth animated silver shimmer"""
    def __init__(self, speed: float = 4.5, wavelength: float = 10.0) -> None:
        super().__init__()
        self.speed = speed
        self.wavelength = wavelength

    def render(self, task: Task) -> Text:
        phase = time.monotonic() * self.speed
        styled_text = Text()

        for i, char in enumerate(task.description):
            wave = (math.sin((i / self.wavelength) - phase) + 1.0) / 2.0
            sheen = wave ** 2.5

            # Interpolate between dark slate silver (100, 105, 115) and bright silver-white (248, 250, 255)
            r = int(100 + (248 - 100) * sheen)
            g = int(105 + (250 - 105) * sheen)
            b = int(115 + (255 - 115) * sheen)

            weight = "bold " if sheen > 0.75 else ""
            styled_text.append(char, style=f"{weight}rgb({r},{g},{b})")

        return styled_text

def on_command_finish(*args, **kwargs) -> None:
    """Runs automatically after any command completes successfully."""
    console.print()
    console.print(
        Rule(
            title="[dim]Developed by[/dim] [bold rgb(210,215,225)]Suyash Kumar Dubey[/bold rgb(210,215,225)]",
            style="rgb(100,105,115)",
        )
    )

# ----- Helper functions ----- #
def _get_db() -> DatabaseManager:
    logger.debug("Preparing the local vault database")
    ensure_user_config(return_a_value=False)
    return DatabaseManager()

def _find_video(query: str, db: DatabaseManager) -> VideoRecord:
    if not query:
        logger.info("Pass a valid Video ID or Title in order to delete a video | PASSED_QUERY=%s", query)
        console.print("[red on yellow]✗ Pass a value, empty values are not accepted.[/red on yellow]")
        raise typer.Exit(code=1)
    try:
        result = resolve_video(query, db)
    except VideoNotFoundError as exc:
        logger.warning("Video lookup failed")
        console.print(f"[red on yellow]✗ {exc}[/red on yellow]")
        raise typer.Exit(code=1)

    if isinstance(result, tuple):
        matches, msg = result
        console.print(f"[yellow]{msg}[/yellow]")
        for index, item in enumerate(matches):
            console.print(f"  {index+1}. {item.title} [dim]{item.video_id}[/dim]")
        raise typer.Exit(code=1)
    else:
        return result

def _find_executable(app_name: str) -> str | None:
    found_in_path = shutil.which(app_name)
    if found_in_path:
        return found_in_path

    if sys.platform == "win32":
        exe_name = app_name if app_name.lower().endswith(".exe") else f"{app_name}.exe"

        common_dirs = [
            Path(os.environ.get("ProgramFiles", "C:\\Program Files")),
            Path(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)")),
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs",
        ]

        for base_dir in common_dirs:
            if not base_dir.exists():
                continue
            for match in base_dir.rglob(exe_name):
                if match.is_file():
                    return str(match)

    return None

def _build_player_args(
    exe_path: str,
    file_path: str,
    start_sec: int,
    subtitle_path: str | None = None,
) -> list[str]:
    """Builds player-specific CLI flags for timestamps and external subtitles."""
    exe_lower = Path(exe_path).name.lower()
    args = [exe_path]
    has_sub = bool(subtitle_path and Path(subtitle_path).exists())

    if "vlc" in exe_lower:
        if start_sec > 0:
            args.append(f"--start-time={start_sec}")
        if has_sub:
            args.append(f"--sub-file={subtitle_path}")
        args.append(file_path)
        return args

    if "mpv" in exe_lower:
        if start_sec > 0:
            args.append(f"--start={start_sec}")
        if has_sub:
            args.append(f"--sub-files={subtitle_path}")
        args.append(file_path)
        return args

    if "mpc-hc" in exe_lower or "mpc-be" in exe_lower:
        args.append(file_path)
        if start_sec > 0:
            args.extend(["/start", str(start_sec * 1000)])
        if has_sub:
            args.extend(["/sub", str(subtitle_path)])
        return args

    # Fallback for unknown players
    args.append(file_path)
    return args


def _launch_player(
    file_path: str,
    start_sec: int = 0,
    player_name: str | None = None,
    subtitle_path: str | None = None,
) -> None:
    """Finds the requested player or falls back to the OS default / web browser."""
    if not player_name:
        for candidate in ("mpv", "vlc"):
            if _find_executable(candidate):
                player_name = candidate
                break

    exe_path = _find_executable(player_name) if player_name else None

    if exe_path:
        logger.info("Launching video with player=%s at second=%d", player_name, start_sec)
        console.print(f"[green]Launching {player_name}...[/green]")
        cmd = _build_player_args(exe_path, file_path, start_sec, subtitle_path)
        subprocess.Popen(cmd)
        return

    if player_name:
        logger.warning("Requested player was not found; using the operating-system default")
        console.print(f"[yellow]'{player_name}' not found locally. Falling back...[/yellow]")

    if sys.platform == "win32":
        logger.info("Opening video with the operating-system default player")
        os.startfile(file_path)
    elif sys.platform == "linux":
        logger.info("Opening video with the operating-system default player")
        subprocess.Popen(["xdg-open", file_path])
    else:
        logger.info("Opening video with the operating-system default player")
        webbrowser.open(Path(file_path).resolve().as_uri())

# ----- Typer commands ----- #
@app.callback(result_callback=on_command_finish)
def main_callback(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed logs"),
) -> None:
    setup_logger(console_logger_verbose=verbose, file_logger_verbose=True)
    logger.info("LocalPlayer CLI started")

    has_update, current, latest = check_for_update()
    ctx.obj = {
        "has_update": has_update,
        "current": current,
        "latest": latest,
    }

    if has_update and ctx.invoked_subcommand != "update":
        console.print(Panel(
            f"[bold yellow]Update available![/bold yellow] ({current} -> [bold green]{latest}[/bold green])\n"
            f"Run [bold cyan]localplayer update[/bold cyan] to update",
            border_style="yellow",
            expand=False
        ))

@app.command(name="add")
def add_video(
    url: str = typer.Argument(..., help="Youtube video URL to download and index"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed logs"),
) -> None:
    """Download a video, extract transcripts, and save it to your local vault."""
    if verbose:
        setup_logger(console_logger_verbose=True, file_logger_verbose=True)
    logger.info("Starting video download")

    def _on_progress(stage: str, pct: float | None) -> None:
        if pct is None:
            progress.update(task_id, description=stage, total=None)
        else:
            progress.update(task_id, description=stage, total=100.0, completed=pct)

    with Progress(
        SpinnerColumn(style="rgb(200,205,215)"),
        SilverWaveColumn(),
        BarColumn(complete_style="rgb(210,215,225)", finished_style="green"),
        TaskProgressColumn(),
        TimeRemainingColumn(),
        refresh_per_second=25,
        transient=True,
    ) as progress:
        task_id = progress.add_task("Fetching metadata...", total=None)
        try:
            record = download_video(url, _get_db(), on_progress=_on_progress)
        except Exception as exc:
            logger.exception("Video download failed")
            console.print(f"[red]✗ Download Failed: {exc}[/red]")
            raise typer.Exit(code=1)

    console.print(f"[green]✓ Saved Successfully:[/green] {record.title} ({record.video_id})")
    logger.info("Video saved successfully | video_id=%s", record.video_id)

@app.command(name="list")
def list_videos(
    status: VideoStatus | None = typer.Option(None, "--status", "-s", help="Filter videos by there status and list them")
) -> None:
    """List down all the downloaded videos available in your vault."""
    logger.info("Listing videos | status=%s", status.value if status else "all")
    videos = _get_db().list_videos(status)
    logger.info("Listed %d videos", len(videos))

    if not videos:
        console.print("[yellow]No video in your vault yet. Try adding a video using the `add` command. To know more run `localplayer --help'[/yellow]")
        return

    table = Table(title="Localplayer Vault")
    table.add_column("ID")
    table.add_column("Title")
    table.add_column("Duration")
    table.add_column("Status")
    table.add_column("Size")

    for video in videos:
        format_duration = f"{video.duration_sec // 60}: {video.duration_sec % 60:02d}"
        format_size = f"{video.file_size_bytes / (1024 * 1024):.1f} MB"
        table.add_row(video.video_id, video.title, format_duration, video.status, format_size)

    console.print(table)

@app.command(name="search")
def search_videos(
    query: str = typer.Argument(..., help="Phrase to search inside the transcripts")
) -> None:
    """Search for downloadd videos either by title or any word related to video."""
    logger.info("Searching transcript index")
    matches = _get_db().search_transcripts(query)
    logger.info("Transcript search returned %d matches", len(matches))

    if not matches:
        console.print(f"[yellow]No transcript matches found for '{query}'.[/yellow]")
        return

    table = Table(title="Search Result", expand=True)
    table.add_column("Index")
    table.add_column("Title")
    table.add_column("Duration")
    table.add_column("Cue Text")

    for index, match in enumerate(matches):
        minutes, seconds = divmod(match.start_sec, 60)
        formatted_time = f"{minutes}:{seconds:02d}"
        table.add_row(str(index), match.video_title, formatted_time, match.cue_text)

    console.print(table)

@app.command(name="info")
def info(
    title_or_id: str = typer.Argument(..., help="Video title or ID")
) -> None:
    """Get information for specific downloaded video (like: title, channel, duration etc)"""
    video = _find_video(title_or_id, _get_db())
    logger.info("Showing video information | video_id=%s", video.video_id)
    minutes, seconds = divmod(video.duration_sec, 60)
    formatted_time = f"{minutes}:{seconds:02d}"
    formatted_size = f"{video.file_size_bytes / (1024 * 1024):.1f} MB"

    console.print(f'''
        Title: {video.title}
        Channel: {video.channel}
        Video_ID: {video.video_id}
        Status: {video.status.value}
        Duration: {formatted_time}
        Size: {formatted_size}
        File Path: {video.file_path}
        Subtitle Path: {video.subtitle_path}
    ''')

@app.command(name="play")
def play_video(
    title_or_id: str = typer.Argument(..., help="Name or ID of video to play"),
    at: int = typer.Option(0, "--at", "-t", help="Time in seconds to start video from"),
    player_name: str | None = typer.Option(None, "--player", "-p", help="Name of the media player to open video with")
) -> None:
    """Play the downloaded video with optional transcripts."""
    logger.info("Preparing playback | start_second=%d", at)
    db = _get_db()
    video = _find_video(title_or_id, db)

    if not video.file_path or not Path(video.file_path).exists():
        logger.error("Video file is missing | video_id=%s", video.video_id)
        console.print(f"[red on yellow]✗ Video not found! For more details: {get_logs_dir() / 'log.log'}[/red on yellow]")
        raise typer.Exit(code=1)

    db.update_playback(video.video_id, position_sec=at)
    logger.debug("Playback position stored | video_id=%s", video.video_id)
    _launch_player(
        file_path=video.file_path,
        start_sec=at,
        player_name=player_name,
        subtitle_path=video.subtitle_path,
    )

@app.command("delete")
def delete_video(
    title_or_id: str = typer.Argument(..., help="Video title or ID"),
    force: bool = typer.Option(False, "--force", "-f", help="Delete the video without asking for confirmation")
    ) -> None:
    """Delete the video from your vault"""
    db = _get_db()
    video = _find_video(title_or_id, db)

    console.print(f'''[bold white]Following are the details of the video to be deleted[/bold white]
    
    1)[bold red]Video Title:[/bold red] [bold yellow]{video.title}[/bold yellow]
    2)[bold red]Video ID:[/bold red] [bold yellow]{video.video_id}[/bold yellow]
    3)[bold red]Size of Media:[/bold red] [bold yellow]{video.file_size_bytes / (1024 * 1024):.1f} MB[/bold yellow]
    
    [red]Note: Deletion may take some time, so please [bold]'DO NOT'[/bold] terminate the process once started![/red]''', justify="left")

    confirmed = True
    if not force:
        confirmed = typer.confirm(
        f"Delete '{video.title}' and all of its downloaded files?",
        default=False
        )

    if confirmed:
        try:
            send2trash.send2trash(get_downloads_path() / video.video_id)
        except FileNotFoundError:
            pass
        except Exception as e:
            logger.exception("Unable to remove the files | Error:%s", e)
            console.print("[red]Could not remove downloaded files[/red]")
            raise typer.Exit(code=1)
        
        try:
            deleted = db.delete_video(video.video_id)
            if deleted:
                console.print(f"[green]Deleted: {video.title} ({video.video_id})[/green]")
            else:
                console.print('''[red on yellow]Please enter a valid video_id[/red on yellow]
                [green]TIP:[/green][bold white]You can use [/bold white][bold]'localplayer list'[/bold] [bold white]command to list all the available videos, and then grab the video id of the video you want to delete[/bold white]''')
        except Exception as exc:
            logger.exception("Unable to delete respective database entry for requested video_id deletion | VIDEO_ID: %s", exc)
            console.print('''[bold white]We successfully removed the files and folders but was[/bold white] [red]not able[/red] [bold white]to delete the entry in the database[/bold white]

            [green]Your deleted files are safe in trash bin, please retrieve them from trash and rerun the deletion process.[/green]
            ''')
            raise
    else:
        console.print(f"[bold white]Deletion Cancelled[/bold white]")

@app.command(name="guide")
def render_troubleshooting() -> None:
    """Open the troubleshooting guide to resolve issues"""

    def get_resource_path(relative_path: str) -> Path:
        base_path = getattr(sys, "_MEIPASS", Path(__file__).parent.parent)
        return Path(base_path) / relative_path

    class TroubleshootingApp(App):
        BINDINGS = [("q", "quit", "Quit"), ("t", "toggle_toc", "Toggle SideBar")]

        def compose(self) -> ComposeResult:
            md_file = get_resource_path("troubleshooting_cli.md")
            if md_file.exists():
                content = md_file.read_text(encoding="utf-8")
                yield MarkdownViewer(content, show_table_of_contents=True, open_links=False)
            else:
                content = (
                    "File not found, check if the file exists at `~/.localplayer/troubleshooting_cli.md`.\n\n"
                    "If not found, [read the troubleshooting guide on GitHub]"
                    "(https://github.com/suyashkdubey/localplayer/tree/main/src/localplayer/troubleshooting.md)."
                )
                yield Markdown(content, open_links=False)

            yield Footer()

        @on(Markdown.LinkClicked)
        def handle_link_click(self, event: Markdown.LinkClicked) -> None:
            if event.href.startswith(("http://", "https://")):
                event.stop()
                webbrowser.open(event.href)

        def action_toggle_toc(self) -> None:
            viewer = self.query_one(MarkdownViewer)
            viewer.show_table_of_contents = not viewer.show_table_of_contents

    TroubleshootingApp().run()

@app.command(name="update")
def update_application(ctx: typer.Context) -> None:
    """Update the `localplayer` application to the latest version"""
    if not ctx.obj["has_update"]:
        console.print(f"[green]✓ No update available! Localplayer is up to date (v{ctx.obj['current']})[/green]")
        raise typer.Exit()

    latest = ctx.obj["latest"]
    current = ctx.obj["current"]

    with Progress(
        SpinnerColumn(style="rgb(200,205,215)"),
        SilverWaveColumn(),
        refresh_per_second=25,
        transient=True,
    ) as progress:
        task_id = progress.add_task(f"Preparing update ({current} → {latest})...", total=None)

        progress.update(task_id, description=f"Downloading and installing LocalPlayer v{latest}...")
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--upgrade", "localplayer"],
            capture_output=True,
            text=True,
        )

        if result.returncode == 0:
            progress.update(task_id, description="Verifying installation...")
            time.sleep(1.5)

    if result.returncode == 0:
        console.print(f"[bold green]✓ Successfully updated LocalPlayer to v{latest}![/bold green]")
    else:
        logger.error("Self-update failed: %s", result.stderr)
        console.print(
            "[red]✗ Update failed.[/red] Try running manually:\n"
            f"[bold cyan]{sys.executable} -m pip install --upgrade localplayer[/bold cyan]"
        )
        raise typer.Exit(code=1)