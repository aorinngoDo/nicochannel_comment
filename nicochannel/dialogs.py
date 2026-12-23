"""対話モードで表示するダイアログ."""

from typing import Optional

from prompt_toolkit.completion import PathCompleter
from prompt_toolkit.shortcuts import checkboxlist_dialog, input_dialog, yes_no_dialog

from sheeta_utils import Video


def ask_url() -> Optional[str]:
    """URL を入力させる. キャンセルされた場合は None."""
    return input_dialog(
        title='URLを入力',
        text='ニコニコチャンネルプラスのチャンネルURL もしくは 動画URL',
    ).run()


def confirm_download_all() -> bool:
    return yes_no_dialog(
        title='ダウンロード確認',
        text='チャンネルURLが入力されたようです. 全ての動画コメントをダウンロードしますか?',
    ).run()


def select_videos(videos: list[Video]) -> list[Video]:
    """ダウンロードする動画を選択させる. キャンセルされた場合は空リスト."""
    selected = checkboxlist_dialog(
        title='ダウンロードする動画を選択',
        text='コメントをダウンロードする動画を選択してください.',
        values=[(video, f'{video.title} ({(video.display_date or "")[:10]})') for video in videos],
    ).run()
    return selected or []


def ask_output_path(default: str) -> Optional[str]:
    """出力先ファイルパスを入力させる. キャンセルされた場合は None."""
    return input_dialog(
        title='出力先ファイルパス',
        text='出力先ファイルパスを入力してください. 上下キーで補完できます.',
        completer=PathCompleter(only_directories=True),
        default=default,
    ).run()
