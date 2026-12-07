import pytest
import sqlite3

from localplayer.core.database import DatabaseManager
from localplayer.core.models import VideoRecord, VideoStatus

@pytest.fixture
def database(tmp_path) -> DatabaseManager:
    return DatabaseManager(db_path=tmp_path / "test.db")

@pytest.fixture
def database_with_sample_video(database) -> DatabaseManager:
    sample_video = VideoRecord(
        video_id="sample_video_1",
        title="Sample Video A",
        channel="XYZ Channel",
        duration_sec=60,
        source_url="https://example.com",
        status=VideoStatus.DOWNLOADING,
    )

    database.upsert_video(sample_video)

    return database

def test_upsert_video_insert(database_with_sample_video):
    sample_video = database_with_sample_video.get_video("sample_video_1")

    with sqlite3.connect(database_with_sample_video.db_path) as connection:
        row = connection.execute(
            """
            SELECT video_id, title, channel, duration_sec, source_url, status
            FROM videos
            WHERE video_id = ?
            """,
            (sample_video.video_id,)
        ).fetchone()

    assert row == (
        sample_video.video_id,
        sample_video.title,
        sample_video.channel,
        sample_video.duration_sec,
        sample_video.source_url,
        sample_video.status.value,
    )

def test_upsert_video_update(database_with_sample_video):
    edited_sample_video = VideoRecord(
        video_id="sample_video_1",
        title="Sample Video A CHANGED",
        channel="XYZ Channel",
        duration_sec=60,
        source_url="https://example.com",
        status=VideoStatus.DOWNLOADING,
    )
    sample_video = database_with_sample_video.get_video("sample_video_1")
    database_with_sample_video.upsert_video(edited_sample_video)

    with sqlite3.connect(database_with_sample_video.db_path) as connection:
        row = connection.execute(
            """
            SELECT video_id, title, channel, duration_sec, source_url, status
            FROM videos
            WHERE video_id = ?
            """,
            (edited_sample_video.video_id,)
        ).fetchone()

    assert row == (
        edited_sample_video.video_id,
        edited_sample_video.title,
        edited_sample_video.channel,
        edited_sample_video.duration_sec,
        edited_sample_video.source_url,
        edited_sample_video.status
    )

def test_update_video(database_with_sample_video):
    update_sample_video = database_with_sample_video.get_video("sample_video_1")

    database_with_sample_video.update_video(
        video_id=update_sample_video.video_id,
        status=VideoStatus.READY
    )

    with sqlite3.connect(database_with_sample_video.db_path) as connection:
        row = connection.execute(
            """
            SELECT video_id, title, channel, duration_sec, source_url, status
            FROM videos
            WHERE video_id = ?
            """,
            (update_sample_video.video_id,)
        ).fetchone()

    assert row == (
        update_sample_video.video_id,
        update_sample_video.title,
        update_sample_video.channel,
        update_sample_video.duration_sec,
        update_sample_video.source_url,
        VideoStatus.READY.value,
    )


def test_get_video_returns_record(database, tmp_path):
    video = VideoRecord("get-id", "Get Me", "Channel", 42, "https://example.com/get", VideoStatus.QUEUED)
    database.upsert_video(video)

    assert database.get_video("get-id") == video
    assert database.get_video("missing") is None


def test_list_videos_can_filter_by_status(database):
    database.upsert_video(VideoRecord("old", "Old", "Channel", 10, "url-old", VideoStatus.FAILED, created_at="2020-01-01T00:00:00+00:00"))
    database.upsert_video(VideoRecord("new-ready", "New Ready", "Channel", 20, "url-new", VideoStatus.READY, created_at="2024-01-01T00:00:00+00:00"))

    listed = database.list_videos()
    assert [video.video_id for video in listed] == ["new-ready", "old"]
    assert [video.video_id for video in database.list_videos(VideoStatus.READY)] == ["new-ready"]


def test_update_playback(database):
    database.upsert_video(VideoRecord("playback", "Playback", "Channel", 100, "url", VideoStatus.READY))

    database.update_playback("playback", position_sec=37, is_completed=True)

    with sqlite3.connect(database.db_path) as connection:
        row = connection.execute(
            "SELECT last_position_sec, is_completed FROM playback_state WHERE video_id = ?",
            ("playback",),
        ).fetchone()
    assert row == (37, 1)


def test_index_search_and_replace_transcript(database):
    database.upsert_video(VideoRecord("video-1", "A Great Video", "Channel", 100, "url", VideoStatus.READY))

    database.index_transcript("video-1", [(1, "welcome to the show"), (12, "another cue")])
    matches = database.search_transcripts("welcome")
    assert len(matches) == 1
    assert matches[0].video_id == "video-1"
    assert matches[0].video_title == "A Great Video"
    assert matches[0].start_sec == 1
    assert matches[0].cue_text == "welcome to the show"

    database.index_transcript("video-1", [(20, "replacement cue")])
    assert database.search_transcripts("welcome") == []
    assert len(database.search_transcripts("replacement")) == 1


def test_search_transcripts_blank_returns_empty(database):
    assert database.search_transcripts("   ") == []


def test_delete_video(database):
    database.upsert_video(VideoRecord("delete-me", "Delete Me", "Channel", 100, "url", VideoStatus.READY))
    database.index_transcript("delete-me", [(5, "delete cue")])

    assert database.delete_video("delete-me") is True
    assert database.delete_video("delete-me") is False
    assert database.get_video("delete-me") is None
    assert database.search_transcripts("delete") == []