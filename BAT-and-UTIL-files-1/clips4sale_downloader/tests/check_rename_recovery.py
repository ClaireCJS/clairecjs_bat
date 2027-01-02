"""Simulate a crash after rename and verify journal replay repairs history."""
from pathlib import Path
import json
import sys
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as parent
from modes import fetlife

class Panel:
    def log(self, value): pass
    def draw_status(self, value): pass

class Controls:
    def checkpoint(self, panel, label): return True

root = Path(__file__).resolve().parents[1] / 'test-artifacts' / ('rename-recovery-' + uuid.uuid4().hex)
folder = root / 'accounts' / 'Ada@fetlife'
folder.mkdir(parents=True)
history = root / 'history'
history.mkdir()
database = history / 'history.db'
source = folder / 'Ada@fetlife_202611281234_456_Ada_ _Portrait_.jpg'
target = folder / fetlife.repair_filename(source.name)
target.write_bytes(b'expected content')
record = {'key': 'ada:pictures:456', 'file': target.name, 'sha256': fetlife.hash_file(target)}
ledger = parent.DownloadDatabase(database)
ledger.connection.execute('CREATE TABLE filename_rename_journal (source TEXT PRIMARY KEY, target TEXT NOT NULL, records TEXT NOT NULL, status TEXT NOT NULL, sha256 TEXT NOT NULL)')
ledger.connection.execute('INSERT INTO filename_rename_journal VALUES (?,?,?,?,?)',
    (str(source), str(target), json.dumps([record]), 'pending', fetlife.hash_file(target)))
source2 = folder / 'Ada@fetlife_202611281234_457_Ada_ _Other_.jpg'
target2 = folder / fetlife.repair_filename(source2.name)
source2.write_bytes(b'pending content')
record2 = {'key': 'ada:pictures:457', 'file': target2.name, 'sha256': fetlife.hash_file(source2)}
ledger.connection.execute('INSERT INTO filename_rename_journal VALUES (?,?,?,?,?)',
    (str(source2), str(target2), json.dumps([record2]), 'pending', fetlife.hash_file(source2)))
ledger.close()
with patch.object(parent, 'PRIVATE_DATABASE_PATH', database), patch.object(parent, 'HISTORY_ROOT', history), \
     patch.object(fetlife, 'account_library_root', return_value=root / 'accounts'):
    fetlife.daily_filename_doctor(parent, Panel(), Controls())
assert fetlife.read_history(history / 'fetlife-downloads.jsonl')[record['key']]['file'] == target.name
assert fetlife.read_history(history / 'fetlife-downloads.jsonl')[record2['key']]['file'] == target2.name
assert target2.read_bytes() == b'pending content' and not source2.exists()
ledger = parent.DownloadDatabase(database)
assert all(row[0] == 'complete' for row in ledger.connection.execute('SELECT status FROM filename_rename_journal'))
ledger.close()
print('Interrupted rename recovery passed.')
