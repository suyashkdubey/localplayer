import pytest

from localplayer.core.exceptions import VideoNotFoundError
from localplayer.core.models import VideoRecord, VideoStatus
from localplayer.core.resolver import resolve_video


class FakeDatabase:
    def __init__(self, videos):
        self.videos = videos

    def get_video(self, query):
        for video in self.videos:
            if video.video_id == query:
                return video
        return None

    def list_videos(self):
        return self.videos


@pytest.fixture
def videos():
    return [
        VideoRecord("alpha", "Alpha Video", "Channel", 60, "url-alpha", VideoStatus.READY),
        VideoRecord("beta", "Beta Video", "Channel", 60, "url-beta", VideoStatus.READY),
        VideoRecord("beta-two", "Beta Documentary", "Channel", 60, "url-beta-two", VideoStatus.READY),
    ]


def test_resolve_video_by_id(videos):
    assert resolve_video("alpha", FakeDatabase(videos)) is videos[0]


def test_resolve_video_by_unique_title_match(videos):
    assert resolve_video("alpha video", FakeDatabase(videos)) is videos[0]


def test_resolve_video_reports_ambiguous_title_matches(videos):
    result = resolve_video("beta ", FakeDatabase(videos))
    assert isinstance(result, tuple)
    matches, message = result
    assert matches == videos[1:]
    assert "2 results" in message


def test_resolve_video_uses_fuzzy_title_match(videos):
    result = resolve_video("alpa vidoe", FakeDatabase(videos[:1]))
    assert result is videos[0]


def test_resolve_video_raises_when_not_found(videos):
    with pytest.raises(VideoNotFoundError, match="No video matching"):
        resolve_video("completely unrelated", FakeDatabase(videos))
