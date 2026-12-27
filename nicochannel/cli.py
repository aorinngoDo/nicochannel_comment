"""コマンドライン引数の解釈と全体の流れ."""

import argparse
import logging
import os
from typing import Optional

from sheeta_utils import PageType, SheetaClient, SheetaError, SheetaUrl, Video, parse_url

from . import dialogs
from .comments import fetch_comments
from .output_path import avoid_other_videos_file, default_path, expand_template, resolve_path
from .xml_writer import build_xml, save_xml

logger = logging.getLogger(__name__)


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='nicochannel.jp comment(s) downloader.', add_help=True)
    parser.add_argument('nico_url', help='Video URL or Channel URL.', nargs='?', default=None)
    parser.add_argument('-v', '--verbose', action='store_true', help="Verbose log output")
    parser.add_argument('-o', '--output', help='Output directory / filename.')
    parser.add_argument('--allow-broken-timestamp', action='store_true', help='Save comments that may have broken timestamps. It is recommended to add this option for videos longer than 8 hours.')
    parser.add_argument('-b', '--batch', action='store_true', help='Non-interactive mode. If no output is specified in the argument, the default value is used.')
    return parser.parse_args(argv)


def select_content_ids(client: SheetaClient, url: SheetaUrl, batch: bool) -> list[str]:
    """ダウンロードする動画の ID を決める."""
    if url.page_type is PageType.VIDEO:
        return [url.content_id]
    videos = client.list_videos(url.channel_id, url.tag)
    if not batch and not dialogs.confirm_download_all():
        videos = dialogs.select_videos(videos)
    return [video.content_id for video in videos]


def decide_path(video: Video, args: argparse.Namespace) -> Optional[str]:
    """保存先を決める. 対話画面でキャンセルされた場合は None."""
    if args.output:
        requested = expand_template(args.output, video)
    elif args.batch:
        requested = default_path(video)
    else:
        requested = dialogs.ask_output_path(default_path(video))
        if requested is None:
            return None
    return resolve_path(requested, video)


def download(
    client: SheetaClient, url: SheetaUrl, content_id: str, args: argparse.Namespace, used_paths: set[str]
) -> None:
    """動画1件のコメントを保存する. 保存先は used_paths に追加される."""
    video = client.get_video(content_id, url.channel_id)
    if video.comment_group_id is None:
        logger.warning('%s にはコメント欄がないため, スキップします.', video.title)
        return
    path = decide_path(video, args)
    if path is None:
        logger.warning('キャンセルされました.')
        return
    path = avoid_other_videos_file(path, video, used_paths)
    used_paths.add(path)
    if os.path.exists(path):
        logger.info('%s は既に存在します.', path)
        return

    logger.info('%s にコメントファイルを出力します.', path)
    comments = fetch_comments(client, video)
    logger.info('%d 件のコメントを取得しました.', len(comments))
    save_xml(build_xml(comments, video.comment_group_id, args.allow_broken_timestamp), path)
    logger.info('%s にコメントを保存しました.', path)


def main(argv: Optional[list[str]] = None) -> int:
    """終了コードを返す."""
    args = parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO)

    if args.nico_url is None and args.batch:
        logger.error('URLが指定されていません.')
        return 1
    nico_url = args.nico_url or dialogs.ask_url()
    if not nico_url:
        logger.error('URLが入力されませんでした.')
        return 1

    try:
        url = parse_url(nico_url)
        if url.page_type is PageType.LIVE:
            logger.error('ライブのURLには対応していません: %s', nico_url)
            return 1
        client = SheetaClient(url.domain)
        content_ids = select_content_ids(client, url, args.batch)
    except SheetaError as e:
        logger.error('%s は非対応のURLの可能性があります. (%s)', nico_url, e)
        return 1

    failed = []
    used_paths: set[str] = set()
    for content_id in content_ids:
        try:
            download(client, url, content_id, args, used_paths)
        except (SheetaError, OSError) as e:
            logger.error('動画 %s のコメントを保存できませんでした: %s', content_id, e)
            failed.append(content_id)
    if failed:
        logger.error('%d 件中 %d 件の動画で失敗しました: %s', len(content_ids), len(failed), ', '.join(failed))
        return 1

    logger.info('処理が完了しました.')
    return 0
