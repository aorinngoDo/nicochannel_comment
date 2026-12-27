"""コメントのニコニコ形式 XML への変換と保存."""

import logging
import unicodedata
import xml.etree.ElementTree as ET
from typing import Optional
from xml.dom import minidom

import dateutil.parser

logger = logging.getLogger(__name__)

# これより後ろ (約9時間) のコメントは, サーバー側で時刻が壊れている可能性がある
MAX_RELIABLE_PLAYBACK_SEC = 32000


def _remove_control_characters(text: str) -> str:
    return ''.join(ch for ch in text if unicodedata.category(ch)[0] != 'C')


def build_xml(comments: list[dict], comment_group_id: str, allow_broken_timestamp: bool = False) -> ET.Element:
    """コメントを <packet> 要素に変換する.

    allow_broken_timestamp が False の場合, 時刻が壊れている可能性のあるコメントは含めない.
    """
    packet = ET.Element('packet')
    skipped = 0
    for comment in comments:
        playback_sec = int(comment['playback_time'])
        if not allow_broken_timestamp and playback_sec > MAX_RELIABLE_PLAYBACK_SEC:
            skipped += 1
            continue
        ET.SubElement(packet, 'chat', {
            'thread': comment_group_id,
            'vpos': str(playback_sec * 100),
            'date': str(int(dateutil.parser.parse(comment['created_at']).timestamp())),
            'user_id': str(comment['sender_id']),
            'name': _remove_control_characters(str(comment['nickname'])),
        }).text = _remove_control_characters(str(comment['message']))
    if skipped:
        logger.warning(
            'コメントのタイムスタンプが破損している可能性があるため, %d 件のコメントをスキップしました. '
            '保存するには --allow-broken-timestamp オプションを指定してください.', skipped)
    return packet


def read_comment_group_id(path: str) -> Optional[str]:
    """保存済みファイルがどの動画のものかを返す. 判別できない場合は None."""
    try:
        for _, element in ET.iterparse(path):
            if element.tag == 'chat':
                return element.get('thread')
    except (ET.ParseError, OSError) as e:
        logger.debug(e)
    return None


def save_xml(packet: ET.Element, path: str) -> None:
    document = minidom.parseString(ET.tostring(packet, 'utf-8'))
    with open(path, 'w', encoding='utf-8') as f:
        document.writexml(f, encoding='utf-8', newl='\n', indent='')
