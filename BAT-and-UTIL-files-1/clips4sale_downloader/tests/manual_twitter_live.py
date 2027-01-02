"""Run one explicitly selected X photo through the downloader in isolation."""
from pathlib import Path
from types import SimpleNamespace
import os
import sys
import uuid

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import clip4sale_preview_downloader as parent
from modes import twitter

fixture = root / 'test-artifacts' / ('twitter-live-' + uuid.uuid4().hex)
(fixture / 'accounts').mkdir(parents=True)
parent.HISTORY_ROOT = fixture / 'history'
os.environ['PRN'] = str(fixture)
args = SimpleNamespace(url='https://x.com/ClioCJS/status/2086634343473062208/photo/1',
    profile_dir=Path(os.environ['APPDATA']) / 'Clips4SaleDownloader' / 'twitter-browser-profile',
    headless=True, browser='chrome', ffmpeg='ffmpeg', ffprobe='ffprobe', max_scrolls=20,
    max_clips=1, fresh=False, dry_run=False, _twitter_prior_completed=False)
result = twitter.run(args, parent)
print('Live test result:', result, 'fixture:', fixture, flush=True)
sys.exit(result)
