import html
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

# Matches any inline VTT/HTML tag such as <c>, </c>, or <00:01:41.200>
_TAG_PATTERN = re.compile(r"<[^>]+>")

def vtt_timestamp_to_sec(timestamp: str) -> int:
    """Converts a WebVTT timestamp (HH:MM:SS.mmm or MM:SS.mmm) into total integer seconds."""
    clean_ts = timestamp.strip().split(".")[0]
    parts = [int(part) for part in clean_ts.split(":")]

    if len(parts) == 3:
        hours, minutes, seconds = parts
        return hours * 3600 + minutes * 60 + seconds
    if len(parts) == 2:
        minutes, seconds = parts
        return minutes * 60 + seconds

    raise ValueError(f"Invalid VTT timestamp format: {timestamp!r}")

def parse_vtt_file(vtt_path: Path) -> list[tuple[int, str]]:
    """Parses a .vtt subtitle file into a deduplicated list of (start_sec, clean_text) tuples."""
    if not vtt_path.exists():
        logger.warning("Subtitles | VTT file not found | path=%s", vtt_path)
        return []

    logger.debug("Subtitles | Parsing VTT file | path=%s", vtt_path)
    lines = vtt_path.read_text(encoding="utf-8").splitlines()
    # Appending an empty line ensures the very last cue block in the file is flushed
    lines.append("")

    cues: list[tuple[int, str]] = []
    current_start_sec: int | None = None
    current_lines: list[str] = []
    last_text: str = ""

    for raw_line in lines:
        line = raw_line.strip()

        if not line:
            # Blank line marks the end of the current cue block
            if current_start_sec is not None and current_lines:
                joined = " ".join(current_lines)
                no_tags = _TAG_PATTERN.sub("", joined)
                unescaped = html.unescape(no_tags)
                clean_text = " ".join(unescaped.split())

                if clean_text and clean_text != last_text:
                    cues.append((current_start_sec, clean_text))
                    last_text = clean_text

            current_start_sec = None
            current_lines = []

        elif "-->" in line:
            # Timestamp line, e.g., "00:01:40.000 --> 00:01:43.000 align:start"
            start_str = line.split("-->")[0].strip()
            try:
                current_start_sec = vtt_timestamp_to_sec(start_str)
            except ValueError as exc:
                logger.warning("Subtitles | Skipping malformed timestamp | line=%r | error=%s", line, exc)
                current_start_sec = None
                current_lines = []

        elif current_start_sec is not None:
            # Spoken text line inside an active timestamp block
            current_lines.append(line)

    logger.info("Subtitles | Parsed %d unique cues | path=%s", len(cues), vtt_path.name)
    return cues