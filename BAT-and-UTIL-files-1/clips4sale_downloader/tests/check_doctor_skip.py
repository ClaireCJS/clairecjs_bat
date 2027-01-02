"""A skipped doctor leaves its files and daily marker untouched."""
from pathlib import Path
import sys
import threading
import uuid
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as parent
from modes import fetlife

root = Path(__file__).resolve().parents[1] / 'test-artifacts' / ('doctor-skip-' + uuid.uuid4().hex)
folder = root / 'accounts' / 'Ada@fetlife'
folder.mkdir(parents=True)
sample = folder / 'Ada@fetlife_202611281234_456_Ada_ _Portrait_.jpg'
sample.write_bytes(b'fixture')
class Panel:
    def log(self, message): pass
    def draw_status(self, message): pass
class Controls:
    skip_requested = threading.Event()
    stop_requested = threading.Event()
    def checkpoint(self, panel, label): return False
controls = Controls()
controls.skip_requested.set()
controls.stop_requested.set()
history = root / 'history'
with patch.object(parent, 'PRIVATE_DATABASE_PATH', history / 'history.db'), \
     patch.object(parent, 'HISTORY_ROOT', history), \
     patch.object(fetlife, 'account_library_root', return_value=root / 'accounts'):
    fetlife.daily_filename_doctor(parent, Panel(), controls)
    assert sample.exists() and not controls.skip_requested.is_set()
    ledger = parent.DownloadDatabase(history / 'history.db')
    assert ledger.metadata('fetlife-filename-doctor-date') is None
    ledger.close()
print('Doctor skip preserves files and does not mark today complete.')
