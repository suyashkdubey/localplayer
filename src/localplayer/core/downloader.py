import logging
from pathlib import Path
from typing import Callable

import yt_dlp

from localplayer.core.database import DatabaseManager
from localplayer.core.models import VideoRecord, VideoStatus
from localplayer.core.paths import get_downloads_path
from localplayer.core.subtitles import parse_vtt_file

logger = logging.getLogger(__name__)


def _find_downloaded_files(video_dir: Path) -> tuple[str | None, str | None, str | None]:
    """Scans a video's download folder and returns (video_path, thumbnail_path, subtitle_path)."""
    video_path: str | None = None
    thumbnail_path: str | None = None
    subtitle_path: str | None = None

    if not video_dir.exists():
        return video_path, thumbnail_path, subtitle_path

    for file in video_dir.iterdir():
        if not file.is_file():
            continue
        suffix = file.suffix.lower()
        if suffix == ".mp4":
            video_path = str(file)
        elif suffix in {".jpg", ".jpeg", ".png", ".webp"}:
            thumbnail_path = str(file)
        elif suffix == ".vtt":
            subtitle_path = str(file)

    return video_path, thumbnail_path, subtitle_path


def download_video(
    url: str,
    db: DatabaseManager,
    on_progress: Callable[[float], None] | None = None,
) -> VideoRecord:
    """Downloads a video, its thumbnail, and English subtitles, then indexes them in SQLite."""

    def _progress_hook(d: dict) -> None:
        if d.get("status") != "downloading" or on_progress is None:
            return
        
        downloaded = d.get("downloaded_bytes") or 0
        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        if total > 0:
            percent = min(100.0, (downloaded / total) * 100.0)
            on_progress("Downloading streams...", percent)
        else:
            # Fallback when youtube sends fragmented chunks without total_bytes
            frag_idx = d.get("fragment_index") or 0
            frag_count = d.get("fragment_count") or 0
            if frag_count > 0:
                percent = min(100.0, (frag_idx / frag_count) * 100)
                on_progress("Downloading streams...", percent)

    ydl_opts: dict = {
        "outtmpl": str(get_downloads_path() / "%(id)s" / "%(id)s.%(ext)s"),
        "format": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best",
        "merge_output_format": "mp4",
        "writethumbnail": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["en"],
        "subtitlesformat": "vtt",
        "ignoreerrors": "only_download",
        "sleep_interval_subtitles": 2,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [_progress_hook],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        logger.info("Fetching video metadata")
        if on_progress:
            on_progress("Fetching Metadata...", None)
        info = ydl.extract_info(url, download=False)
        if not info:
            raise RuntimeError(f"Could not extract video metadata for URL: {url}")

        video_id = info["id"]
        record = VideoRecord(
            video_id=video_id,
            title=info.get("title") or "Untitled",
            channel=info.get("uploader") or "Unknown",
            duration_sec=int(info.get("duration") or 0),
            source_url=url,
            status=VideoStatus.DOWNLOADING,
        )
        logger.info("Video metadata retrieved | video_id=%s | title=%s", video_id, record.title)
        db.upsert_video(record)

        try:
            logger.info("Starting media download | video_id=%s", video_id)
            if on_progress:
                on_progress("Downloading Streams...", 0.0)
            ydl.process_ie_result(info, download=True)

            video_dir = get_downloads_path() / video_id
            video_path, thumb_path, sub_path = _find_downloaded_files(video_dir)

            if not video_path:
                raise RuntimeError(f"Download finished but no .mp4 file found in {video_dir}")

            file_size = Path(video_path).stat().st_size

            if sub_path:
                if on_progress:
                    on_progress("Indexing subtitles...", None)
                cues = parse_vtt_file(Path(sub_path))
                db.index_transcript(video_id, cues)
            else:
                logger.warning("Downloader | No English subtitles available | video_id=%s", video_id)

            db.update_video(
                video_id=video_id,
                status=VideoStatus.READY,
                file_path=video_path,
                thumbnail_path=thumb_path,
                subtitle_path=sub_path,
                file_size_bytes=file_size,
            )
            logger.info("Downloader | Completed successfully | video_id=%s | size=%d bytes", video_id, file_size)

            saved_record = db.get_video(video_id)
            return saved_record if saved_record is not None else record

        except Exception:
            logger.exception("Downloader | Download failed | video_id=%s", video_id)
            db.update_video(video_id=video_id, status=VideoStatus.FAILED)
            raise