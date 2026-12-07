from types import SimpleNamespace
from pathlib import Path

import pytest
import typer

import localplayer.cli.app as cli
from localplayer.core.models import TranscriptMatch, VideoRecord, VideoStatus


class RecordingConsole:
    def __init__(self):
        self.messages = []

    def print(self, message="", *args, **kwargs):
        self.messages.append(str(message))


class FakeProgress:
    def __init__(self, *args, **kwargs):
        self.updates = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def add_task(self, description, **kwargs):
        return 1

    def update(self, task_id, **kwargs):
        self.updates.append(kwargs)


class FakeTable:
    def __init__(self, *args, **kwargs):
        self.columns = []
        self.rows = []

    def add_column(self, name):
        self.columns.append(name)

    def add_row(self, *values):
        self.rows.append(values)


@pytest.fixture
def console(monkeypatch):
    recording = RecordingConsole()
    monkeypatch.setattr(cli, "console", recording)
    return recording


@pytest.fixture
def video(tmp_path):
    file_path = tmp_path / "video.mp4"
    file_path.write_bytes(b"video")
    return VideoRecord(
        "video-1", "Test Video", "Test Channel", 125,
        "https://example.com/video", VideoStatus.READY,
        file_path=str(file_path), subtitle_path=None,
        file_size_bytes=1024 * 1024,
    )


def test_add_video_downloads_and_reports_success(monkeypatch, console):
    record = VideoRecord("added", "Added Video", "Channel", 10, "url", VideoStatus.READY)

    def fake_download(url, db, on_progress):
        on_progress("Downloading", 50)
        on_progress("Indexing", None)
        return record

    monkeypatch.setattr(cli, "Progress", FakeProgress)
    monkeypatch.setattr(cli, "download_video", fake_download)
    monkeypatch.setattr(cli, "_get_db", lambda: object())

    cli.add_video("https://example.com", verbose=False)

    assert any("Saved Successfully" in message for message in console.messages)


def test_add_video_exits_on_download_failure(monkeypatch, console):
    monkeypatch.setattr(cli, "Progress", FakeProgress)
    monkeypatch.setattr(cli, "_get_db", lambda: object())
    monkeypatch.setattr(cli, "download_video", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("boom")))

    with pytest.raises(typer.Exit):
        cli.add_video("bad-url", verbose=False)


def test_list_videos_empty(monkeypatch, console):
    db = SimpleNamespace(list_videos=lambda status: [])
    monkeypatch.setattr(cli, "_get_db", lambda: db)

    cli.list_videos(status=None)

    assert any("No video in your vault" in message for message in console.messages)


def test_list_videos_renders_table(monkeypatch, console, video):
    db = SimpleNamespace(list_videos=lambda status: [video])
    monkeypatch.setattr(cli, "_get_db", lambda: db)
    monkeypatch.setattr(cli, "Table", FakeTable)

    cli.list_videos(status=VideoStatus.READY)

    assert any(isinstance(message, str) for message in console.messages)


def test_search_videos_renders_matches(monkeypatch, console):
    match = TranscriptMatch("video-1", "Test Video", 65, "find this phrase")
    db = SimpleNamespace(search_transcripts=lambda query: [match])
    monkeypatch.setattr(cli, "_get_db", lambda: db)
    monkeypatch.setattr(cli, "Table", FakeTable)

    cli.search_videos("phrase")

    assert len(console.messages) == 1


def test_search_videos_empty(monkeypatch, console):
    db = SimpleNamespace(search_transcripts=lambda query: [])
    monkeypatch.setattr(cli, "_get_db", lambda: db)

    cli.search_videos("missing")

    assert any("No transcript matches" in message for message in console.messages)


def test_info_renders_video_details(monkeypatch, console, video):
    db = object()
    monkeypatch.setattr(cli, "_get_db", lambda: db)
    monkeypatch.setattr(cli, "_find_video", lambda query, database: video)

    cli.info("video-1")

    assert any("Title: Test Video" in message for message in console.messages)


def test_play_video_updates_position_and_launches(monkeypatch, video):
    calls = {}
    db = SimpleNamespace(update_playback=lambda video_id, position_sec: calls.setdefault("playback", (video_id, position_sec)))
    monkeypatch.setattr(cli, "_get_db", lambda: db)
    monkeypatch.setattr(cli, "_find_video", lambda query, database: video)
    monkeypatch.setattr(cli, "_launch_player", lambda **kwargs: calls.setdefault("launch", kwargs))

    cli.play_video("video-1", at=30, player_name="mpv")

    assert calls["playback"] == ("video-1", 30)
    assert calls["launch"]["start_sec"] == 30


def test_play_video_exits_when_file_missing(monkeypatch, console, video):
    video.file_path = "/definitely/missing/video.mp4"
    db = SimpleNamespace()
    monkeypatch.setattr(cli, "_get_db", lambda: db)
    monkeypatch.setattr(cli, "_find_video", lambda query, database: video)

    with pytest.raises(typer.Exit):
        cli.play_video("video-1", at=0, player_name=None)


def test_delete_video_force_removes_files_and_database(monkeypatch, console, video, tmp_path):
    calls = {}
    db = SimpleNamespace(delete_video=lambda video_id: calls.setdefault("delete", video_id) or True)
    monkeypatch.setattr(cli, "_get_db", lambda: db)
    monkeypatch.setattr(cli, "_find_video", lambda query, database: video)
    monkeypatch.setattr(cli, "get_downloads_path", lambda: tmp_path)
    monkeypatch.setattr(cli.send2trash, "send2trash", lambda path: calls.setdefault("trash", path))

    cli.delete_video("video-1", force=True)

    assert calls["delete"] == "video-1"
    assert calls["trash"] == tmp_path / "video-1"
    assert any("Deleted: Test Video" in message for message in console.messages)


def test_delete_video_cancelled_does_not_delete(monkeypatch, console, video):
    db = SimpleNamespace(delete_video=lambda video_id: pytest.fail("should not delete"))
    monkeypatch.setattr(cli, "_get_db", lambda: db)
    monkeypatch.setattr(cli, "_find_video", lambda query, database: video)
    monkeypatch.setattr(cli.typer, "confirm", lambda *args, **kwargs: False)

    cli.delete_video("video-1", force=False)

    assert any("Deletion Cancelled" in message for message in console.messages)


def test_render_troubleshooting_runs_app(monkeypatch):
    called = {}
    monkeypatch.setattr(cli.App, "run", lambda self: called.setdefault("ran", True))

    cli.render_troubleshooting()

    assert called["ran"] is True


def test_update_application_no_update(monkeypatch, console):
    ctx = SimpleNamespace(obj={"has_update": False, "current": "0.1.0", "latest": "0.1.0"})

    with pytest.raises(typer.Exit):
        cli.update_application(ctx)

    assert any("No update available" in message for message in console.messages)


def test_update_application_runs_pip_upgrade(monkeypatch, console):
    ctx = SimpleNamespace(obj={"has_update": True, "current": "0.1.0", "latest": "0.2.0"})
    monkeypatch.setattr(cli, "Progress", FakeProgress)
    monkeypatch.setattr(cli.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=0, stderr=""))
    monkeypatch.setattr(cli.time, "sleep", lambda seconds: None)

    cli.update_application(ctx)

    assert any("Successfully updated" in message for message in console.messages)
