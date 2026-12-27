"""prompt_toolkit にキー入力を送り, 実際のダイアログを操作する."""

import pytest
from prompt_toolkit.application import create_app_session
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput

from nicochannel import dialogs

from .conftest import video

TAB, ENTER, DOWN = '\t', '\r', '\x1b[B'


@pytest.fixture
def keys():
    with create_pipe_input() as pipe, create_app_session(input=pipe, output=DummyOutput()):
        yield pipe


def test_ask_url(keys):
    keys.send_text('https://ex.jp' + ENTER + ENTER)
    assert dialogs.ask_url() == 'https://ex.jp'


def test_ask_url_cancelled(keys):
    keys.send_text(TAB + TAB + ENTER)
    assert dialogs.ask_url() is None


def test_ask_output_path_default(keys):
    keys.send_text(ENTER + ENTER)
    assert dialogs.ask_output_path('/a/b.xml') == '/a/b.xml'


def test_select_videos(keys):
    videos = [video('a'), video('b', display_date=None), video('c')]
    keys.send_text(ENTER + DOWN + DOWN + ENTER + TAB + ENTER)
    assert dialogs.select_videos(videos) == [videos[0], videos[2]]


def test_select_videos_cancelled(keys):
    keys.send_text(TAB + TAB + ENTER)
    assert dialogs.select_videos([video('a')]) == []
