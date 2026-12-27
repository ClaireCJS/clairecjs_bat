"""Offline Twitter/X URL, history, and top-off checks."""

from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as downloader
from modes import twitter


def main():
    assert twitter.url_parts('https://x.com/Some_User') == ('Some_User', 'all', None)
    assert twitter.url_parts('https://twitter.com/Some_User/media') == ('Some_User', 'all', None)
    assert twitter.url_parts('https://x.com/Some_User/photos') == ('Some_User', 'photos', None)
    assert twitter.url_parts('https://x.com/Some_User/videos') == ('Some_User', 'videos', None)
    assert twitter.url_parts('https://x.com/Some_User/status/123/photo/1') == ('Some_User', 'photo', '123')
    assert twitter.url_parts('https://x.com/Some_User/status/123/video/1') == ('Some_User', 'video', '123')
    assert twitter.identity('https://x.com/Some_User/media') == twitter.identity('https://twitter.com/some_user')
    assert twitter.top_off_posts(['4', '3', '2'], {'3', '2'}, True) == ['4']
    assert twitter.top_off_posts(['4', '3', '2'], {'3', '2'}, False) == ['4', '3', '2']
    media_id, url = twitter.photo_url('https://pbs.twimg.com/media/XYZ?format=jpg&name=small')
    assert media_id == 'XYZ' and 'name=orig' in url and 'format=jpg' in url
    assert twitter.photo_url('https://abs.twimg.com/sticky/default_profile_images/logo.png') is None
    assert twitter.video_url('https://video.twimg.com/ext_tw_video/123/pu/vid/720x1280/clip.mp4')
    with tempfile.TemporaryDirectory(prefix='twitter-mode-') as directory:
        database = Path(directory) / 'private' / 'history' / 'clips4sale-downloads.db'
        ledger = downloader.DownloadDatabase(database)
        try:
            listing = 'https://x.com/Some_User/media'
            scope = downloader.twitter_scope(listing)
            run_id = ledger.start_scope_run(scope, listing, Path(directory) / 'accounts')
            ledger.finish_scope_run(run_id, {'studio': 'Some_User', 'category': 'All Media',
                                             'discovered': 10, 'selected': 10, 'completed': True,
                                             'errors': []})
            assert ledger.completed_twitter_activity('https://twitter.com/some_user')
            assert not (Path(directory) / 'accounts').exists()
            assert ledger.resumable_runs() == []
        finally:
            ledger.close()
    print('Twitter/X mode offline checks passed.')


if __name__ == '__main__':
    main()
