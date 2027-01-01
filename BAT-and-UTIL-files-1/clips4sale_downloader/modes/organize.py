"""Verified, opt-in relocation of Clips4Sale media tracked by the ledger."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import shutil


def digest(path: Path) -> str:
    """Compute the SHA-256 hex digest of path."""
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def unique_path(path: Path) -> Path:
    """Return a collision-safe path by appending (1), (2), etc. before the suffix."""
    candidate = path
    number = 1
    while candidate.exists():
        candidate = path.with_name(f'{path.stem} ({number}){path.suffix}')
        number += 1
    return candidate


def existing_roots(connection, defaults):
    """Collect candidate accounts repository root directories from defaults and DB."""
    roots = list(defaults)
    roots.extend(Path(row[0]) for row in connection.execute(
        "SELECT DISTINCT destination FROM run_history WHERE destination IS NOT NULL "
        "AND lower(destination) LIKE '%clips4sale_previews%'"
    ) if row[0])
    result = []
    seen = set()
    for root in roots:
        root = Path(root).expanduser()
        key = str(root).casefold()
        if key not in seen and root.is_dir():
            seen.add(key)
            result.append(root)
    return result


def configured_accounts_roots():
    """Return distinct configured accounts locations in preference order."""
    choices = []
    for name in ('PRN', 'PRN1'):
        value = os.environ.get(name, '').strip().strip('"')
        if value:
            choices.append(Path(os.path.expandvars(value)).expanduser() / 'accounts')
    choices.append(Path(r'M:\p\accounts'))
    unique = []
    for choice in choices:
        if all(os.path.normcase(os.path.abspath(choice)) !=
               os.path.normcase(os.path.abspath(previous)) for previous in unique):
            unique.append(choice)
    return unique


def choose_accounts_root(input_fn=input, say=print):
    """Use an existing accounts repository, or ask where to create one."""
    unique = configured_accounts_roots()
    suggested = unique[0]
    if suggested.is_dir():
        return suggested
    say(f'📁 Accounts folder does not exist: {suggested}')
    while True:
        answer = input_fn('Accounts repository: [1] create suggested folder, '
                          '[2] enter another accounts folder, [0] skip: ').strip()
        if answer == '0':
            return None
        if answer == '1':
            target = suggested
        elif answer == '2':
            entered = input_fn('Full path to the accounts folder: ').strip().strip('"')
            if not entered:
                continue
            target = Path(os.path.expandvars(entered)).expanduser()
        else:
            continue
        if not target.is_dir():
            if input_fn(f'Create {target}? [y/N]: ').strip().casefold() not in {'y', 'yes'}:
                continue
            target.mkdir(parents=True, exist_ok=True)
        return target


def review_clips4sale_moves(connection, roots, safe_filename, input_fn=input, say=print,
                           accounts_root=None):
    """Move verified tracked media from preview folders into the accounts repository.

    The original remains until the new bytes and ledger path are both durable.
    Files belonging to a live downloader process are excluded.
    """
    from clairecjs_utils.claire_progressbar import RainbowTqdm
    studios = {str(row[0]): str(row[1]) for row in connection.execute(
        "SELECT studio_id, studio FROM run_history WHERE studio IS NOT NULL AND studio != '' "
        "ORDER BY started_at"
    )}
    studios.update({str(row[0]): str(row[1]) for row in connection.execute(
        "SELECT studio_id, studio FROM discovery_cache WHERE studio IS NOT NULL AND studio != '' "
        "ORDER BY completed_at"
    )})
    roots = [Path(root) for root in roots if Path(root).is_dir()]
    candidates = []
    by_source = {}
    ambiguous = set()
    rows = list(connection.execute(
        "SELECT rowid, studio_id, path, bytes, sha256, owner_pid FROM media "
        "WHERE status='success' AND path IS NOT NULL"
    ))
    progress = RainbowTqdm(total=len(rows), desc='🔎 Checking Clips4Sale locations', unit='file')
    for row in rows:
        if row['owner_pid']:
            progress.update(1)
            continue
        source = Path(row['path'])
        if not source.is_file() or source.is_symlink():
            progress.update(1)
            continue
        studio = studios.get(str(row['studio_id']))
        if not studio:
            continue
        for root in roots:
            flat = os.path.normcase(os.path.abspath(source.parent)) == os.path.normcase(os.path.abspath(root))
            done = (source.parent.name.casefold() in {'done', '_done'} and
                    os.path.normcase(os.path.abspath(source.parent.parent)) ==
                    os.path.normcase(os.path.abspath(root)))
            relative = None
            try:
                relative = source.relative_to(root)
            except ValueError:
                pass
            in_wrong_studio_folder = (relative is not None and len(relative.parts) >= 2 and
                                      any(part.casefold().endswith('@clips4sale') for part in relative.parts[:-1]))
            if flat or done or in_wrong_studio_folder:
                key = os.path.normcase(os.path.abspath(source))
                if key in by_source and by_source[key][2] != studio:
                    ambiguous.add(key)
                else:
                    by_source[key] = (row['rowid'], source, studio, row['bytes'], row['sha256'])
                break
        progress.update(1)
    progress.close()
    candidates = [item for key, item in by_source.items() if key not in ambiguous]
    if ambiguous:
        say(f'⚠️ {len(ambiguous)} file(s) have conflicting studio ownership in history; left in place.')
    if not candidates:
        return 0
    accounts_root = (Path(accounts_root) if accounts_root is not None else
                     choose_accounts_root(input_fn, say))
    if accounts_root is None:
        say('↩️ Clips4Sale relocation skipped; files left in place.')
        return 0
    if not accounts_root.is_dir():
        raise ValueError(f'Accounts folder does not exist: {accounts_root}')
    if any(accounts_root == root or accounts_root in root.parents or root in accounts_root.parents
           for root in roots):
        raise ValueError('Accounts folder must be separate from the preview folders.')
    say(f'\n📦 Found {len(candidates)} tracked Clips4Sale media file(s) in preview folders.')
    say(f'📁 Destination: {accounts_root}\\<studio>@clips4sale')
    say('Each move copies, verifies, updates history, then recycles the original.')
    if input_fn('Move these into the accounts repository? [y/N]: ').strip().casefold() not in {'y', 'yes'}:
        say('↩️ Clips4Sale files left in place.')
        return 0
    from send2trash import send2trash
    moved = 0
    for index, (rowid, source, studio, known_size, known_hash) in enumerate(candidates, 1):
        try:
            folder = accounts_root / (safe_filename(studio) + '@clips4sale')
            folder.mkdir(parents=True, exist_ok=True)
            target = unique_path(folder / source.name)
            say(f'📦 [{index}/{len(candidates)}] Moving {source.name} → {folder} (verifying)')
            before_size = source.stat().st_size
            if known_size is not None and before_size != known_size:
                raise RuntimeError('source size changed; original preserved')
            before_hash = digest(source)
            if known_hash and known_hash != before_hash:
                raise RuntimeError('source hash differs from history; original preserved')
            with source.open('rb') as reader, target.open('xb') as writer:
                shutil.copyfileobj(reader, writer, 1024 * 1024)
                writer.flush()
                os.fsync(writer.fileno())
            if target.stat().st_size != before_size or digest(target) != before_hash:
                raise RuntimeError('copy verification failed; both files preserved')
            if source.stat().st_size != before_size or digest(source) != before_hash:
                raise RuntimeError('source changed while moving; both files preserved')
            connection.execute(
                "UPDATE media SET path=?, mtime_ns=?, sha256=? WHERE path=? AND status='success'",
                (str(target), target.stat().st_mtime_ns, before_hash, str(source)),
            )
            if not connection.execute('SELECT changes()').fetchone()[0]:
                raise RuntimeError('history changed concurrently; both files preserved')
            send2trash(str(source))
            moved += 1
        except Exception as exc:
            say(f'⚠️ Could not move {source}: {exc}; existing files were preserved.')
    say(f'✅ Moved {moved}/{len(candidates)} Clips4Sale files; originals went to the Recycle Bin.')
    return moved
