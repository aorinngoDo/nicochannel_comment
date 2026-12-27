import os

import pytest

from nicochannel import cli, dialogs

from .conftest import video

CHANNEL = 'https://ex.jp/ch'
VIDEO = f'{CHANNEL}/video/v1'


def files():
    return sorted(os.listdir())


def test_single_video(client):
    assert cli.main([VIDEO, '-b']) == 0
    assert files() == ['title-v1.xml']


@pytest.mark.parametrize('output, expected', [
    ('a.xml', 'a.xml'),
    ('a', 'a.xml'),
    ('100%.xml', '100%.xml'),
    ('%(title)s', 'title-v1.xml'),
    ('%(title)s_%(display_date)s', 'title-v1_20240101.xml'),
    ('[%(content_code)s] %(title)s.xml', '[v1] title-v1.xml'),
    ('%(unknown)s', 'title-v1.xml'),
    ('missing_dir/a.xml', 'title-v1.xml'),
])
def test_output_option(client, output, expected):
    client.videos = [video(content_code='v1')]
    assert cli.main([VIDEO, '-b', '-o', output]) == 0
    assert files() == [expected]


def test_output_directory(client):
    os.mkdir('dir')
    assert cli.main([VIDEO, '-b', '-o', 'dir']) == 0
    assert os.listdir('dir') == ['title-v1.xml']


def test_existing_file_is_kept(client):
    cli.main([VIDEO, '-b'])
    before = os.stat('title-v1.xml').st_mtime_ns
    client.comments = []
    assert cli.main([VIDEO, '-b']) == 0
    assert files() == ['title-v1.xml']
    assert os.stat('title-v1.xml').st_mtime_ns == before


def test_videos_with_same_title(client):
    a, b, c = (video(name, title='same') for name in ('a', 'b', 'c'))
    client.videos = [b, a]
    assert cli.main([CHANNEL, '-b']) == 0
    assert files() == ['same.xml', 'same_a.xml']
    # 同名の新しい動画が増えても, 保存済みのものは二重に保存しない
    client.videos = [c, b, a]
    assert cli.main([CHANNEL, '-b']) == 0
    assert files() == ['same.xml', 'same_a.xml', 'same_c.xml']


def test_failure_does_not_stop_other_videos(client):
    client.videos = [video(name) for name in ('a', 'b', 'c')]
    client.broken = {'b'}
    assert cli.main([CHANNEL, '-b']) == 1
    assert files() == ['title-a.xml', 'title-c.xml']


def test_video_without_comments_is_skipped(client):
    client.videos = [video(video_comment_setting=None), video('v2')]
    assert cli.main([CHANNEL, '-b']) == 0
    assert files() == ['title-v2.xml']


@pytest.mark.parametrize('argv', [['-b'], [f'{CHANNEL}/live/v1', '-b'], ['http://ex.jp', '-b'], ['x', '-b']])
def test_invalid_url(client, argv):
    assert cli.main(argv) == 1
    assert files() == []


def test_interactive(client, monkeypatch):
    client.videos = [video(name) for name in ('a', 'b', 'c')]
    monkeypatch.setattr(dialogs, 'ask_url', lambda: CHANNEL)
    monkeypatch.setattr(dialogs, 'confirm_download_all', lambda: False)
    monkeypatch.setattr(dialogs, 'select_videos', lambda videos: videos[1:])
    answers = iter([None, 'chosen'])
    monkeypatch.setattr(dialogs, 'ask_output_path', lambda default: next(answers))
    assert cli.main([]) == 0
    assert files() == ['chosen.xml']


def test_url_dialog_cancelled(client, monkeypatch):
    monkeypatch.setattr(dialogs, 'ask_url', lambda: None)
    assert cli.main([]) == 1
