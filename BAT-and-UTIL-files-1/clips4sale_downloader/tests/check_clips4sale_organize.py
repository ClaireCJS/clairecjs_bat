"""Small isolated check for optional per-studio relocation."""

import hashlib
from pathlib import Path
import sqlite3
import sys
import tempfile
import types
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modes.organize import choose_accounts_root, review_clips4sale_moves


def main():
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary) / 'clips4sale_previews'
        root.mkdir()
        accounts = Path(temporary) / 'accounts'
        accounts.mkdir()
        source = root / 'Test Studio - Category - Clip.mp4'
        source.write_bytes(b'preview bytes')
        database = sqlite3.connect(':memory:', isolation_level=None)
        database.row_factory = sqlite3.Row
        database.executescript('''
            CREATE TABLE run_history(studio_id TEXT, studio TEXT, started_at TEXT);
            CREATE TABLE discovery_cache(studio_id TEXT, studio TEXT, completed_at TEXT);
            CREATE TABLE media(studio_id TEXT, path TEXT, bytes INTEGER,
                               sha256 TEXT, owner_pid INTEGER, status TEXT, mtime_ns INTEGER);
            INSERT INTO run_history VALUES('123', 'Test Studio', '2026-01-01');
        ''')
        database.execute('INSERT INTO media(studio_id,path,bytes,sha256,status) VALUES(?,?,?,?,?)',
                         ('123', str(source), source.stat().st_size,
                          hashlib.sha256(source.read_bytes()).hexdigest(), 'success'))
        assert review_clips4sale_moves(database, [root], lambda value: value,
                                       accounts_root=accounts,
                                       input_fn=lambda _: 'n', say=lambda _: None) == 0
        assert source.exists()
        recycled = []
        fake = types.ModuleType('send2trash')
        fake.send2trash = lambda path: (recycled.append(path), Path(path).unlink())
        with patch.dict(sys.modules, {'send2trash': fake}):
            assert review_clips4sale_moves(database, [root], lambda value: value,
                                           accounts_root=accounts,
                                           input_fn=lambda _: 'y', say=lambda _: None) == 1
        target = accounts / 'Test Studio@clips4sale' / source.name
        assert target.read_bytes() == b'preview bytes'
        assert not source.exists() and recycled == [str(source)]
        assert database.execute('SELECT path FROM media').fetchone()[0] == str(target)
        # Recover files already moved by v0.13.18 into the wrong preview subfolder.
        misplaced = root / 'Test Studio@clips4sale' / source.name
        misplaced.parent.mkdir()
        misplaced.write_bytes(b'old relocation bytes')
        database.execute('UPDATE media SET path=?, bytes=?, sha256=?',
                         (str(misplaced), misplaced.stat().st_size,
                          hashlib.sha256(misplaced.read_bytes()).hexdigest()))
        with patch.dict(sys.modules, {'send2trash': fake}):
            assert review_clips4sale_moves(database, [root], lambda value: value,
                                           accounts_root=accounts,
                                           input_fn=lambda _: 'y', say=lambda _: None) == 1
        collision = accounts / 'Test Studio@clips4sale' / 'Test Studio - Category - Clip (1).mp4'
        assert collision.read_bytes() == b'old relocation bytes'
        assert database.execute('SELECT path FROM media').fetchone()[0] == str(collision)
        # Missing configured root is a real choice; selecting 1 creates it.
        with patch('modes.organize.configured_accounts_roots',
                   return_value=[Path(temporary) / 'newporn' / 'accounts']):
            answers = iter(['1', 'y'])
            chosen = choose_accounts_root(input_fn=lambda _: next(answers), say=lambda _: None)
            assert chosen == Path(temporary) / 'newporn' / 'accounts' and chosen.is_dir()


if __name__ == '__main__':
    main()
