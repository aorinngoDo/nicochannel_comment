"""コメントファイルの保存先の決定."""

import logging
import os
import re
from datetime import datetime, timezone

from pathvalidate import sanitize_filename

from sheeta_utils import Video

from .xml_writer import read_comment_group_id

logger = logging.getLogger(__name__)

_DATETIME = re.compile(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}')


def to_xml_filename(name: str) -> str:
    """ファイル名に使えない文字を除き, 拡張子を .xml にする."""
    name = str(sanitize_filename(name))
    return name if name.lower().endswith('.xml') else f'{name}.xml'


def default_path(video: Video) -> str:
    return os.path.join(os.getcwd(), to_xml_filename(video.title))


def _template_value(value: str) -> str:
    if _DATETIME.fullmatch(value):
        utc = datetime.strptime(value, '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
        return utc.astimezone().strftime('%Y%m%d')
    return str(sanitize_filename(value))


def expand_template(template: str, video: Video) -> str:
    """-o の %(title)s などを動画情報で置き換える. 日時はローカル時刻の YYYYMMDD になる."""
    values = {key: _template_value(value) for key, value in video.raw.items() if isinstance(value, str)}
    if '%(' not in template:
        return template.replace('%%', '%')
    try:
        return template % values
    except (KeyError, TypeError, ValueError) as e:
        logger.warning('出力先の指定 %s を解釈できないため, デフォルト値を使用します. (%r)', template, e)
        logger.warning('使用できる項目: %s', ', '.join(sorted(values)))
        return default_path(video)


def resolve_path(requested: str, video: Video) -> str:
    """指定された保存先を, 実際に書き込むファイルパスにする.

    既存のディレクトリならその中に動画名で保存する. 保存先のディレクトリが無い場合は既定値を使う.
    """
    if not requested:
        logger.warning('出力先ファイルパスが入力されていないため, デフォルト値を使用します.')
        return default_path(video)
    path = os.path.abspath(requested)
    if os.path.isdir(path):
        return os.path.join(path, to_xml_filename(video.title))
    directory, filename = os.path.split(path)
    if os.path.isdir(directory):
        return os.path.join(directory, to_xml_filename(filename))
    logger.warning('出力先ファイルパスが正しくないため, デフォルト値を使用します.')
    return default_path(video)


def avoid_other_videos_file(path: str, video: Video, used_paths: set[str]) -> str:
    """同名の別の動画のファイルと重なる場合に, 動画 ID を付けたパスにする.

    used_paths は今回の実行で既に割り当てたパス.
    """
    belongs_to_other = path in used_paths
    if not belongs_to_other and os.path.exists(path):
        belongs_to_other = read_comment_group_id(path) not in (None, video.comment_group_id)
    if not belongs_to_other:
        return path
    stem, extension = os.path.splitext(path)
    return f'{stem}_{video.content_id}{extension}'
