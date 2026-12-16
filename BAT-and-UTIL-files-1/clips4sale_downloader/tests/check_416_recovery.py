import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d

root = Path(tempfile.mkdtemp(prefix='c4sdl-416-'))
partial = root / 'clip.mp4.part'
partial.write_bytes(b'old partial')
requests = []

class Response:
    def __init__(self, code):
        self.status_code = code
        self.url = 'https://example.test/clip.mp4'
        self.headers = {'Content-Type': 'video/mp4', 'Content-Length': '3'}
    def __enter__(self): return self
    def __exit__(self, *_): pass
    def raise_for_status(self):
        if self.status_code >= 400: raise RuntimeError('unexpected HTTP error')
    def iter_content(self, _): yield b'new'

class Session:
    def get(self, _url, **kwargs):
        requests.append(kwargs['headers'].copy())
        return Response(416 if len(requests) == 1 else 200)

panel = SimpleNamespace(log=lambda *_: None, transfer_progress=lambda *_: None)
result = d._download_media_one(Session(), d.Media('https://example.test/clip.mp4', 'preview'),
                               root, 'clip', 'https://example.test/', panel)
assert requests[0]['Range'] == 'bytes=11-'
assert 'Range' not in requests[1]
assert partial.read_bytes() == b'old partial'
assert result.read_bytes() == b'new'
print('HTTP 416 full retry preserves existing partial')
