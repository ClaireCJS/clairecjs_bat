"""Completed jobs stay hidden even when their files are later removed."""

from pathlib import Path
import sqlite3
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d
from modes import fetlife

with tempfile.TemporaryDirectory(prefix='caught-up-jobs-') as directory:
    root = Path(directory)
    database = root / 'private' / 'history' / 'clips4sale-downloads.db'
    url = 'https://fetlife.com/MissRaynaBelle'
    scope = d.fetlife_scope(url)
    ledger = d.DownloadDatabase(database)
    try:
        ledger.enqueue_scope_run(scope, url, root)
    finally:
        ledger.close()

    args = SimpleNamespace(url=url)
    def completed_run(job, _parent):
        job._fetlife_user = 'MissRaynaBelle'
        job._fetlife_category = 'All Media'
        job._fetlife_total_found = 10
        job._fetlife_checked = 10
        job._fetlife_total_errors = 0
        return 0

    with patch.object(d, 'PRIVATE_DATABASE_PATH', database), \
         patch.object(d, 'claim_queue_job', return_value=True), \
         patch.object(d, 'release_queued_job'), \
         patch.object(d, 'register_active_run'), \
         patch.object(d, 'unregister_active_run'), \
         patch.object(d, 'active_run_scopes', return_value=set()), \
         patch.object(fetlife, 'account_library_root', return_value=root / 'accounts'), \
         patch.object(fetlife, 'run', side_effect=completed_run):
        assert d.run_fetlife_job(args) == 0
    ledger = d.DownloadDatabase(database)
    try:
        latest = ledger.previous_scope_activity(scope)
        assert latest['status'] == 'complete' and latest['finished_at']
        assert latest['selected'] == 10
        assert ledger.resumable_runs() == []  # No file presence check.
    finally:
        ledger.close()
    assert d.read_jobs_inventory(database)[0] == []

    # An explicit pause-menu F records the same durable caught-up state.
    other = 'https://fetlife.com/Example2'
    manual = SimpleNamespace(url=other)
    def manually_finished(job, _parent):
        job._fetlife_stopped = True
        job._fetlife_manual_caught_up = True
        return 0
    with patch.object(d, 'PRIVATE_DATABASE_PATH', database), \
         patch.object(d, 'claim_queue_job', return_value=True), \
         patch.object(d, 'release_queued_job'), \
         patch.object(d, 'register_active_run'), \
         patch.object(d, 'unregister_active_run'), \
         patch.object(fetlife, 'account_library_root', return_value=root / 'accounts'), \
         patch.object(fetlife, 'run', side_effect=manually_finished):
        assert d.run_fetlife_job(manual) == 0
    connection = sqlite3.connect(database)
    try:
        assert connection.execute('SELECT status FROM run_history WHERE scope_key=? ORDER BY rowid DESC LIMIT 1',
                                  (d.fetlife_scope(other).key,)).fetchone()[0] == 'complete'
    finally:
        connection.close()

    controls = d.RunControls(allow_restart=False)
    controls._handle_key('p')
    controls._handle_key('f')
    assert controls.finish_requested.is_set() and controls.stop_requested.is_set()
    assert not controls.paused.is_set()
    controls = d.RunControls(allow_restart=False)
    controls._handle_key('p')
    controls._handle_key('n')
    assert controls.skip_requested.is_set() and not controls.finish_requested.is_set()

print('FetLife caught-up history, older queue filtering, and pause choices passed')
