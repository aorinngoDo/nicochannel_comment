"""コメントファイルの保存先の決定."""

import logging
import os
import re
from datetime import datetime, timezone

from pathvalidate import sanitize_filename

from sheeta_utils import Video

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
    return to_xml_filename(value)


def expand_template(template: str, video: Video) -> str:
    """-o の %(title)s などを動画情報で置き換える. 日時はローカル時刻の YYYYMMDD になる."""
    values = {key: _template_value(value) for key, value in video.raw.items() if isinstance(value, str)}
    try:
        return template % values
    except TypeError as e:
        logger.debug(e)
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
