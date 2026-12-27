"""Equivalent FetLife vanity URLs share caught-up visibility."""

from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d

with tempfile.TemporaryDirectory(prefix='fetlife-aliases-') as directory:
    database = Path(directory) / 'history.db'
    base = 'https://fetlife.com/MissRaynaBelle'
    alias = 'https://www.fetlife.com/missraynabelle/'
    ledger = d.DownloadDatabase(database)
    try:
        ledger.enqueue_scope_run(d.fetlife_scope(base), base, Path(directory))
        scope = d.fetlife_scope(alias)
        run_id = ledger.start_scope_run(scope, alias, Path(directory))
        ledger.finish_scope_run(run_id, {'completed': True, 'studio': 'MissRaynaBelle',
                                         'clips': [], 'errors': []})
        assert ledger.completed_fetlife_activity(base) is not None
        assert ledger.resumable_runs() == []
    finally:
        ledger.close()
    assert d.read_jobs_inventory(database)[0] == []
print('Trailing slash, case and www variants share completed FetLife job state')
