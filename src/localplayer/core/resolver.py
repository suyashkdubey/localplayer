import logging
import difflib

from localplayer.core.database import DatabaseManager
from localplayer.core.models import VideoRecord
from localplayer.core.exceptions import VideoNotFoundError

logger = logging.getLogger(__name__)

def resolve_video(query: str, db: DatabaseManager) -> VideoRecord | tuple[list[VideoRecord], str]:
    vid = db.get_video(query)
    if vid:
        return vid

    videos = []
    fetched_videos = db.list_videos()
    for video in fetched_videos:
        if query.lower() in video.title.lower():
            videos.append(video)

    if len(videos) == 1:
        return videos[0]
    elif len(videos) > 1:
        logger.info(
            "Video lookup was ambiguous | matches=%d | query_length=%d",
            len(videos),
            len(query),
        )
        return (videos, f"Got {len(videos)} results! Please be more specific...")

    # if still no match
    title_map = {v.title.lower(): v for v in fetched_videos}
    matches = difflib.get_close_matches(query, list(title_map.keys()),n=1, cutoff=0.5)
    if matches:
        matched_video = title_map[matches[0]]
        logger.info("Video lookup used a fuzzy match | video_id=%s", matched_video.video_id)
        return matched_video
    
    logger.info("No local video matched the lookup | query_length=%d", len(query))
    raise VideoNotFoundError(f"No video matching '{query}' found")