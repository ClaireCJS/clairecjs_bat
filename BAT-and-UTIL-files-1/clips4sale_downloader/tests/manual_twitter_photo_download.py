"""Download the observed image from the user's X post through twitter.download_asset."""
from pathlib import Path
import sys
import uuid
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as parent
from modes import twitter

class Context:
    def cookies(self, urls): return []
class Panel:
    def transfer_progress(self, current, total, label): pass

destination = Path(__file__).resolve().parents[1] / 'test-artifacts' / ('x-photo-' + uuid.uuid4().hex)
destination.mkdir(parents=True)
url = 'https://pbs.twimg.com/media/HPU2KQOWQAArPQO?format=jpg&name=orig'
path, digest = twitter.download_asset(Context(), url, 'photo', 'ClioCJS', '2086634343473062208',
                                      'HPU2KQOWQAArPQO', {'posted': '2026-08-09T22:02:00Z',
                                      'text': 'PAFPlayer'}, destination, Panel(), parent)
twitter.verify_image(path)
print('Downloaded and verified:', path, 'sha256:', digest)
