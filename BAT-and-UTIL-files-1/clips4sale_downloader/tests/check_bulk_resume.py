import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d

rows = [
    {'scope_key': 'a', 'listing_url': 'https://fetlife.com/a', 'started_at': '2026-03-01', 'selected': 10, 'errors': 2},
    {'scope_key': 'b', 'listing_url': 'https://www.clips4sale.com/studio/1/x', 'started_at': '2026-02-01', 'selected': 10, 'errors': 8},
    {'scope_key': 'c', 'listing_url': 'https://fetlife.com/c', 'started_at': '2026-01-01', 'selected': None, 'errors': None},
]
assert [x['scope_key'] for x in d.order_bulk_jobs(rows, '3')] == ['c', 'b', 'a']
assert [x['scope_key'] for x in d.order_bulk_jobs(rows, '4')] == ['b', 'a', 'c']
assert [x['scope_key'] for x in d.order_bulk_jobs(rows, '5')] == ['a', 'b', 'c']
database = Path(tempfile.mkdtemp(prefix='bulk-resume-')) / 'history.db'
database.touch()
class Ledger:
    def __init__(self, _): pass
    def resumable_runs(self): return rows
    def close(self): pass
for selection, expected in [('f', ['c', 'a']), ('c', ['b']), ('a', ['c', 'b', 'a'])]:
    answers = iter([selection, '3'])
    with patch.object(d, 'DownloadDatabase', Ledger), patch.object(d, 'job_menu_input', side_effect=lambda _: next(answers)), \
         patch.object(d, 'reserve_job_selection', side_effect=lambda chosen: chosen):
        result = d._choose_resumable_run_once(database)
    assert [x['scope_key'] for x in result] == expected
print('Bulk resume filters and ordering passed')
