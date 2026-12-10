"""Local headless check: two clients share a host and own separate tabs."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d
from playwright.sync_api import sync_playwright

root = Path(tempfile.mkdtemp(prefix='c4sdl-browser-check-'))
d.APP_DATA_ROOT = root
args = SimpleNamespace(profile_dir=root / 'login', browser='chrome')
pool_id = hashlib.sha256((str(args.profile_dir.resolve()) + args.browser).encode()).hexdigest()[:16]
pool = root / 'shared-browsers' / pool_id
profile = pool / 'profile-test'
profile.mkdir(parents=True)
with sync_playwright() as pw:
    host = pw.chromium.launch_persistent_context(str(profile), channel='chrome', headless=True,
                                               args=['--remote-debugging-port=0'])
    try:
        (pool / 'host-test.json').write_text(
            json.dumps({'profile': profile.name, 'pid': os.getpid()}), encoding='utf-8')
        (pool / 'host-stale.json').write_text(
            json.dumps({'profile': 'profile-stale', 'pid': 999999999}), encoding='utf-8')
        progress_events = []
        def status(text):
            print(d.terminal_text(text))
        status.progress = lambda current, total, label: progress_events.append(
            (current, total, label))
        recycled = []
        with patch.object(d, 'recycle_stale_shared_marker',
                          side_effect=lambda marker, _status: recycled.append(marker.name) or True):
            _, first = d.open_shared_browser_tab(pw, args, status)
        assert recycled == ['host-stale.json']
        assert any(total == 2 and 'stale host 1/2' in label
                   for _current, total, label in progress_events)
        assert any(total == 2 and 'Trying shared host 2/2' in label
                   for _current, total, label in progress_events)
        _, second = d.open_shared_browser_tab(pw, args, status)
        first.page.goto('data:text/html,first')
        second.page.goto('data:text/html,second')
        assert len(host.pages) == 3
        extras = [host.new_page() for _ in range(7)]
        assert len(host.pages) == 10
        with patch.object(d, 'browser_executable_for', return_value=None):
            try:
                d.open_shared_browser_tab(pw, args, status)
            except d.DownloadError:
                pass  # Full host correctly proceeds to the new-host path.
            else:
                raise AssertionError('Allocated an eleventh tab in a full host')
        assert len(host.pages) == 10
        for page in extras:
            page.close()
        first.close()
        assert not second.page.is_closed()
        assert second.page.url.endswith('second')
        second.close()
        assert len(host.pages) == 1
        print('Shared host reuse, ten-tab cap and per-client tab cleanup passed')
    finally:
        host.close()
