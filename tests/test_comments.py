import pytest

from nicochannel import comments
from nicochannel.comments import fetch_comments

from .conftest import FakeClient, comment, video


@pytest.mark.parametrize('times', [
    [],
    [5],
    range(25),
    [0] * 3 + [7] * 35 + [8, 20],  # 1ページに収まらない数の, 同じ秒のコメント
    [7] * 10,
])
def test_fetches_every_comment_in_order(monkeypatch, times):
    monkeypatch.setattr(comments, 'PAGE_SIZE', 10)
    expected = [comment(f'{i:03}', t) for i, t in enumerate(times)]
    assert fetch_comments(FakeClient(comments=expected), video()) == expected


@pytest.mark.parametrize('destination, host', [
    ({'send_flag': True}, 'api.messaging.sheeta.com'),
    ({'send_flag': False}, 'comm-api.sheeta.com'),
    (None, 'comm-api.sheeta.com'),
])
def test_comment_server(destination, host):
    client = FakeClient()
    fetch_comments(client, video(comment_server_destination=destination))
    assert client.servers == {f'https://{host}/messages.history'}
