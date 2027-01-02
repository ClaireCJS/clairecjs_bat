"""Portable backup and safe restore of downloader configuration and history."""
from datetime import datetime
import json
import os
from pathlib import Path, PurePosixPath
import sqlite3
import zipfile


def create_backup(root: Path, history: Path, destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    name = 'clips4sale-private-' + datetime.now().strftime('%Y%m%d-%H%M%S')
    target = destination / (name + '.zip')
    number = 1
    while target.exists():
        target = destination / f'{name} ({number}).zip'
        number += 1
    with target.open('xb') as stream, zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
        archive.writestr('manifest.json', json.dumps({'format': 1, 'created': datetime.now().isoformat()}))
        for base, prefix in ((root / 'config', 'config'), (history, 'private/history')):
            if not base.is_dir():
                continue
            for directory, subdirs, files in os.walk(base, followlinks=False):
                directory = Path(directory)
                subdirs[:] = [name for name in subdirs if name != 'backups' and not (directory / name).is_symlink()]
                for name in files:
                    path = directory / name
                    if path.is_symlink() or name.endswith(('-wal', '-shm', '.lock')) or name in {'active-runs.json', 'queue-ownership.db'}:
                        continue
                    relative = (PurePosixPath(prefix) / path.relative_to(base).as_posix()).as_posix()
                    if path.suffix.casefold() in {'.db', '.sqlite', '.sqlite3'}:
                        source = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True, timeout=30)
                        snapshot_path = destination / (target.stem + f'.snapshot-{len(archive.filelist)}.db')
                        if snapshot_path.exists():
                            raise FileExistsError(snapshot_path)
                        snapshot = sqlite3.connect(str(snapshot_path))
                        try:
                            source.backup(snapshot)
                        finally:
                            snapshot.close()
                            source.close()
                        archive.write(snapshot_path, relative)
                    else:
                        archive.write(path, relative)
    with zipfile.ZipFile(target) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f'Backup verification failed: {bad}; archive retained at {target}')
    return target


def restore_backup(archive_path: Path, destination: Path) -> int:
    """Restore alongside existing files, assigning a unique collision suffix."""
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        if archive.testzip():
            raise RuntimeError('Backup integrity check failed.')
        entries = [item for item in archive.infolist() if item.filename != 'manifest.json' and not item.is_dir()]
        for item in entries:
            part = PurePosixPath(item.filename)
            if (part.is_absolute() or '..' in part.parts or not part.parts or
                    any(':' in piece or '\\' in piece for piece in part.parts) or
                    part.parts[0] not in {'config', 'private'}):
                raise ValueError(f'Unsafe backup entry: {item.filename}')
            target = destination.joinpath(*part.parts)
            if any(parent.is_symlink() for parent in target.parents if parent != destination.parent):
                raise ValueError(f'Restore path has a symbolic-link parent: {target}')
        for item in entries:
            target = destination.joinpath(*PurePosixPath(item.filename).parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            original = target
            number = 1
            while target.exists():
                target = original.with_name(f'{original.stem} ({number}){original.suffix}')
                number += 1
            with archive.open(item) as source, target.open('xb') as output:
                while chunk := source.read(1024 * 1024):
                    output.write(chunk)
                output.flush()
                os.fsync(output.fileno())
        return len(entries)
