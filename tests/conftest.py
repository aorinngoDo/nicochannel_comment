import pytest

from nicochannel import cli
from sheeta_utils import ApiError, Video


def comment(id_, playback_time=0, message='m', created_at='2024-01-01T00:00:00.000Z', nickname='n'):
    return {
        'id': str(id_), 'playback_time': playback_time, 'message': message,
        'created_at': created_at, 'sender_id': 's', 'nickname': nickname,
    }


def video(content_id='v1', **raw):
    raw = {
        'title': f'title-{content_id}',
        'display_date': '2024-01-01 12:00:00',
        'video_comment_setting': {'comment_group_id': f'group-{content_id}'},
        'comment_server_destination': {'send_flag': True},
        **raw,
    }
    return Video(f'https://ex.jp/ch/video/{content_id}', content_id, raw)


class FakeClient:
    """SheetaClient の代わり. コメントサーバーの癖 (並び順が不定) も再現する."""

    def __init__(self, videos=(), comments=()):
        self.videos = list(videos)
        self.comments = list(comments)
        self.broken = set()
        self.servers = set()

    def list_videos(self, channel_id=None, tag=None):
        return self.videos

    def get_video(self, content_id, channel_id=None):
        return next(v for v in self.videos if v.content_id == content_id)

    def get_comments_user_token(self, content_id):
        if content_id in self.broken:
            raise ApiError('403')
        return 'token'

    def request_json(self, method, url, json, params):
        self.servers.add(url)
        rest = sorted(
            (c for c in self.comments if c['playback_time'] >= params['oldest_playback_time']),
            key=lambda c: c['playback_time'],
        )
        return rest[:params['limit']][::-1]


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    fake = FakeClient([video()], [comment(1)])
    monkeypatch.setattr(cli, 'SheetaClient', lambda domain: fake)
    return fake
