"""Read-only --jobs totals and compact listing."""

import contextlib
import io
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d

with tempfile.TemporaryDirectory(prefix='jobs-option-') as folder:
    database = Path(folder) / 'history.db'
    ledger = d.DownloadDatabase(database)
    try:
        for url in (
            'https://www.clips4sale.com/studio/123/example',
            'https://www.clips4sale.com/studio/123/example/Cat7-testing',
        ):
            ledger.enqueue_scope_run(d.listing_scope(url), url, Path(folder))
        fetlife = 'https://fetlife.com/Example/videos'
        scope = d.ListingScope('fetlife:example-videos', 'studio', 'fetlife')
        ledger.enqueue_scope_run(scope, fetlife, Path(folder))
        ledger.enqueue_scope_run(scope, fetlife, Path(folder))
    finally:
        ledger.close()
    rows, duplicates = d.read_jobs_inventory(database)
    assert len(rows) == 3 and duplicates == 1
    assert {d.job_inventory_type(row) for row in rows} == {
        'Clips4Sale studio', 'Clips4Sale category', 'FetLife videos'
    }
    hidden = io.StringIO()
    with contextlib.redirect_stdout(hidden):
        assert d.print_jobs_summary(database, input_fn=lambda _: 'n') == 0
    assert '3 distinct' in hidden.getvalue() and 'https://' not in hidden.getvalue()
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown):
        assert d.print_jobs_summary(database, input_fn=lambda _: 'y') == 0
    assert len([line for line in shown.getvalue().splitlines() if 'https://' in line]) == 3
print('--jobs summary, types, deduplication and optional compact listing passed')
