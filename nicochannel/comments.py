"""コメントサーバーからのコメント取得."""

from sheeta_utils import SheetaClient, Video

NEW_COMMENT_SERVER = 'https://api.messaging.sheeta.com'
OLD_COMMENT_SERVER = 'https://comm-api.sheeta.com'
PAGE_SIZE = 500


def fetch_comments(client: SheetaClient, video: Video) -> list[dict]:
    """動画の全コメントを取得する."""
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
    while True:
        page = fetch_page(position, PAGE_SIZE)
        comments.update((comment['id'], comment) for comment in page)
        if len(page) <= 1:
            return list(comments.values())
        last = page[-1]['playback_time']
        position = last if last != position else last + 1
