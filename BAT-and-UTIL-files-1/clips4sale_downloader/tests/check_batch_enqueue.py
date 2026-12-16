import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d

rows = []
class Ledger:
    def __init__(self, _path): pass
    def enqueue_scope_run(self, scope, url, destination):
        rows.append((scope.key, url, destination))
        return str(len(rows)) * 32
    def close(self): pass

urls = ['https://fetlife.com/Alice', 'https://fetlife.com/Bob',
        'https://www.clips4sale.com/studio/123/example']
with patch.object(d, 'DownloadDatabase', Ledger), patch.object(d, 'load_config', return_value={}), \
     patch.object(d, 'cleanup_browser_profile_runs'), patch.object(d, 'set_console_title'):
    assert d._main_impl(['--later', urls[0] + '\u00a0' + urls[1], urls[2], urls[0]]) == 0
    assert [row[1] for row in rows] == urls
    rows.clear()
    assert d._main_impl(['--later', urls[0] + urls[1] + urls[2]]) == 0
    assert [row[1] for row in rows] == urls
    before = len(rows)
    assert d._main_impl(['--later', urls[0], 'https://example.com/bad']) == 1
    assert len(rows) == before
    assert d._main_impl(['--later', urls[0] + 'http://example.com/bad']) == 1
    assert len(rows) == before
print('Batch enqueue order, pasted spaces, duplicates and validation passed')
