"""Exercise filename repairs and durable history with a temporary account library."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as parent
from modes import fetlife

class Panel:
    def log(self, message): pass
    def draw_status(self, message): pass

class Controls:
    def checkpoint(self, panel, label): return True

with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    accounts = base / 'accounts'
    folder = accounts / 'Ada@fetlife'
    folder.mkdir(parents=True)
    old = 'Ada@fetlife_202611281234_456_Ada_ _Portrait_.jpg'
    (folder / old).write_bytes(b'image bytes')
    history = base / 'history'
    history.mkdir()
    record = {'key': 'ada:pictures:456', 'file': old, 'sha256': fetlife.hash_file(folder / old)}
    (history / 'fetlife-downloads.jsonl').write_text(json.dumps(record) + '\n', encoding='utf-8')
    with patch.object(parent, 'PRIVATE_DATABASE_PATH', history / 'db.sqlite'), \
         patch.object(parent, 'HISTORY_ROOT', history), \
         patch.object(fetlife, 'account_library_root', return_value=accounts):
        fetlife.daily_filename_doctor(parent, Panel(), Controls())
        fixed = folder / 'Ada@fetlife_202611281234_456_Portrait.jpg'
        assert fixed.read_bytes() == b'image bytes'
        assert fetlife.read_history(history / 'fetlife-downloads.jsonl')[record['key']]['file'] == fixed.name
        fetlife.daily_filename_doctor(parent, Panel(), Controls())
        assert fixed.exists()
print('Filename doctor and portable history passed.')
