"""Check that queued jobs beyond the first 25 remain selectable."""

import contextlib
import io
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d

database = Path(tempfile.mkdtemp(prefix='job-pages-')) / 'history.db'
ledger = d.DownloadDatabase(database)
try:
    for number in range(130):
        url = f'https://www.clips4sale.com/studio/{10000 + number}/example'
        scope = d.listing_scope(url)
        ledger.enqueue_scope_run(scope, url, Path(tempfile.gettempdir()))
    # A second record for the same scope must not consume a visible slot.
    ledger.enqueue_scope_run(d.listing_scope(url), url, Path(tempfile.gettempdir()))
    assert len(ledger.resumable_runs()) == 130
finally:
    ledger.close()

answers = iter(['n', 'g', '5', '123'])
output = io.StringIO()
with patch.object(d, 'job_menu_input', side_effect=lambda _: next(answers)), \
     patch.object(d, 'reserve_job_selection', side_effect=lambda chosen: chosen), \
     contextlib.redirect_stdout(output):
    chosen = d._choose_resumable_run_once(database)
assert len(chosen) == 1
ledger = d.DownloadDatabase(database)
try:
    assert chosen[0]['scope_key'] == ledger.resumable_runs()[122]['scope_key']
finally:
    ledger.close()
assert '130 distinct jobs' in output.getvalue()
assert 'page 5/6' in output.getvalue()
print('All queued jobs paged and job 123 selectable')
