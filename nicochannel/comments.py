"""コメントサーバーからのコメント取得."""

from sheeta_utils import SheetaClient, Video

NEW_COMMENT_SERVER = 'https://api.messaging.sheeta.com'
OLD_COMMENT_SERVER = 'https://comm-api.sheeta.com'
PAGE_SIZE = 2000


def fetch_comments(client: SheetaClient, video: Video) -> list[dict]:
    """動画の全コメントを, 再生時刻・投稿日時の順で取得する."""
    server = NEW_COMMENT_SERVER if video.uses_new_comment_server else OLD_COMMENT_SERVER
    payload = {
        'token': client.get_comments_user_token(video.content_id),
        'group_id': video.comment_group_id,
    }

    def fetch_page(oldest_playback_time: int, limit: int) -> list[dict]:
        return client.request_json('POST', f'{server}/messages.history', json=payload, params={
            'oldest_playback_time': oldest_playback_time,
            'sort_direction': 'asc',
            'limit': limit,
            'inclusive': 'true',
        })

    comments: dict[str, dict] = {}
    position = 0
    limit = PAGE_SIZE
    while page := fetch_page(position, limit):
        known = len(comments)
        comments.update((comment['id'], comment) for comment in page)

        # サーバーは limit より少し少なく返すことがあり, ページ内の並びも時刻順とは限らない.
        # そのため件数では終わりを判定せず, 次のページが空になるまで進める
        latest = max(comment['playback_time'] for comment in page)
        if latest > position:
            position, limit = latest, PAGE_SIZE
        elif len(comments) > known:
            limit *= 2  # 同じ秒のコメントが1ページに収まっていない可能性がある
        else:
            position, limit = position + 1, PAGE_SIZE
    return sorted(comments.values(), key=lambda c: (c['playback_time'], c['created_at'], c['id']))
