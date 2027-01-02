"""Exercise portable SQLite snapshot, restore, and overwrite refusal."""
from pathlib import Path
import sqlite3
import uuid
from modes.portable_backup import create_backup, restore_backup

temp = Path(__file__).resolve().parents[1] / 'test-artifacts' / ('backup-' + uuid.uuid4().hex)
temp.mkdir(parents=True)
if True:
    root = Path(temp) / 'source'
    config = root / 'config'
    history = root / 'private' / 'history'
    config.mkdir(parents=True)
    history.mkdir(parents=True)
    (config / 'settings.json').write_text('{"ok":true}', encoding='utf-8')
    db = sqlite3.connect(history / 'history.db')
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE test (value TEXT)')
    db.execute("INSERT INTO test VALUES ('retained')")
    db.commit()
    archive = create_backup(root, history, root / 'private' / 'backups')
    restored = Path(temp) / 'restored'
    assert restore_backup(archive, restored) == 2
    check = sqlite3.connect(restored / 'private' / 'history' / 'history.db')
    assert check.execute('SELECT value FROM test').fetchone()[0] == 'retained'
    check.close()
    assert restore_backup(archive, restored) == 2
    assert (restored / 'private' / 'history' / 'history (1).db').exists()
    assert (restored / 'config' / 'settings (1).json').exists()
    db.close()
print('SQLite backup and collision-preserving restore passed.')
