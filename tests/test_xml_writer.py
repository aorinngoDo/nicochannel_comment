import pytest

from nicochannel.xml_writer import build_xml, read_comment_group_id, save_xml

from .conftest import comment


def test_saved_xml(tmp_path):
    path = tmp_path / 'a.xml'
    save_xml(build_xml([comment(1, 12, 'a<b>&\x07あ', nickname='x\ny')], 'g'), str(path))
    assert path.read_text(encoding='utf-8') == (
        '<?xml version="1.0" encoding="utf-8"?>\n<packet>\n'
        '<chat thread="g" vpos="1200" date="1704067200" user_id="s" name="xy">a&lt;b&gt;&amp;あ</chat>\n'
        '</packet>\n'
    )
    assert read_comment_group_id(str(path)) == 'g'


@pytest.mark.parametrize('allow, expected', [(False, ['3200000']), (True, ['3200000', '3200100'])])
def test_broken_timestamp(allow, expected):
    packet = build_xml([comment(1, 32000), comment(2, 32001)], 'g', allow)
    assert [chat.get('vpos') for chat in packet] == expected


@pytest.mark.parametrize('content', ['', 'not xml', '<packet/>'])
def test_unknown_group_id(tmp_path, content):
    path = tmp_path / 'a.xml'
    path.write_text(content)
    assert read_comment_group_id(str(path)) is None
