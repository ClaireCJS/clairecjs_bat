"""Legacy queued jobs can be marked caught up without visiting their URLs."""

from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d

with tempfile.TemporaryDirectory(prefix='mark-caught-up-') as directory:
    database = Path(directory) / 'private' / 'history' / 'clips4sale-downloads.db'
    url = 'https://fetlife.com/MissRaynaBelle'
    scope = d.fetlife_scope(url)
    ledger = d.DownloadDatabase(database)
    try:
        ledger.enqueue_scope_run(scope, url, Path(directory))
        rows = ledger.resumable_runs()
        assert len(rows) == 1
    finally:
        ledger.close()
    with patch.object(d, 'job_is_reserved', return_value=False), \
         patch('builtins.input', return_value='YES'):
        assert d.mark_jobs_caught_up(database, rows, input_fn=lambda _: '1') == 1
    ledger = d.DownloadDatabase(database)
    try:
        completed = ledger.completed_scope_activity(scope)
        assert completed is not None and completed['finished_at']
        assert ledger.resumable_runs() == []
    finally:
        ledger.close()
    assert d.read_jobs_inventory(database)[0] == []
    assert d.parse_job_numbers('8,4 1-3', 8) == [8, 4, 1, 2, 3]

print('Manual caught-up marker survives absent files and hides older queued jobs')
