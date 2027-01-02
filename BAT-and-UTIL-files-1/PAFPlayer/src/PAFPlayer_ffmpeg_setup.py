"""Self-bootstrapping, checksum-verified FFmpeg setup in private PAFPlayer storage."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import ssl
import stat
import subprocess
import sys
import uuid
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import zipfile


MAX_ARCHIVE_BYTES = 2 * 1024 * 1024 * 1024
MAX_UNPACKED_BYTES = 5 * 1024 * 1024 * 1024
MAX_MEMBERS = 10000
MAX_CHECKSUMS_BYTES = 512 * 1024

BTBN_LATEST_BASE = 'https://github.com/BtbN/FFmpeg-Builds/releases/download/latest'
BTBN_CHECKSUMS_URL = BTBN_LATEST_BASE + '/checksums.sha256'

_VERSIONED_LGPL_RE = re.compile(
    r'^ffmpeg-n(\d+(?:\.\d+)*)-latest-win64-lgpl-shared-\1\.zip$'
)
_MASTER_LGPL_NAME = 'ffmpeg-master-latest-win64-lgpl-shared.zip'


def support_root():
    from PAFPlayer_runtime_paths import runtime_root
    return runtime_root() / 'support' / 'ffmpeg'


def _https_open(url, timeout=30):
    req = Request(url, headers={'User-Agent': 'PAFPlayer'})
    context = None
    try:
        import certifi
        context = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        context = None
    if context is not None:
        return urlopen(req, timeout=timeout, context=context)
    return urlopen(req, timeout=timeout)


def _installed_sets(root=None):
    if root is None:
        base = os.environ.get('LOCALAPPDATA') or str(Path.home() / 'AppData' / 'Local')
        found = []
        for candidate in (support_root(), Path(base) / 'PAFPlayer' / 'support' / 'ffmpeg'):
            found.extend(_installed_sets(candidate))
        return sorted(found, reverse=True)
    root = Path(root)
    if not root.is_dir():
        return []
    found = []
    for folder in root.iterdir():
        if not folder.is_dir() or not (folder / 'manifest.json').is_file():
            continue
        binaries = list(folder.rglob('ffmpeg.exe'))
        for ffmpeg in binaries:
            ffplay = ffmpeg.with_name('ffplay.exe')
            if ffplay.is_file():
                found.append((folder.stat().st_mtime_ns, folder, ffmpeg.parent))
                break
    return sorted(found, reverse=True)


def private_binary(name, root=None):
    if os.name != 'nt' or name not in ('ffmpeg', 'ffplay', 'ffprobe'):
        return None
    for _mtime, _folder, bin_dir in _installed_sets(root):
        candidate = bin_dir / (name + '.exe')
        if candidate.is_file():
            return candidate
    return None


def _version(binary):
    result = subprocess.run([str(binary), '-version'], capture_output=True,
                            text=True, timeout=15, check=True)
    line = (result.stdout or '').splitlines()[0] if result.stdout else ''
    if 'version' not in line.casefold():
        raise ValueError(str(binary.name) + ' did not report an FFmpeg version')
    return line.strip()


def _validate_source(url, expected_sha256):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('FFmpeg ZIP source must be an HTTPS URL without embedded credentials')
    digest = str(expected_sha256).strip().lower()
    if not re.fullmatch('[0-9a-f]{64}', digest):
        raise ValueError('Expected SHA-256 must be exactly 64 hexadecimal characters')
    return digest, parsed.hostname


def _safe_extract(archive, target):
    with zipfile.ZipFile(archive) as zipped:
        members = zipped.infolist()
        if len(members) > MAX_MEMBERS or sum(item.file_size for item in members) > MAX_UNPACKED_BYTES:
            raise ValueError('FFmpeg ZIP exceeds the extraction safety limit')
        for item in members:
            normalized = item.filename.replace('\\', '/')
            parts = PurePosixPath(normalized).parts
            mode = item.external_attr >> 16
            if (not parts or normalized.startswith('/') or ':' in parts[0]
                    or any(part in ('', '.', '..') for part in parts)
                    or stat.S_ISLNK(mode)):
                raise ValueError('FFmpeg ZIP contains an unsafe path or link')
            destination = target.joinpath(*parts)
            if item.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                with zipped.open(item) as source, destination.open('xb') as output:
                    shutil.copyfileobj(source, output, length=1024 * 1024)


def parse_lgpl_checksums(text, *, base_url=BTBN_LATEST_BASE):
    """Select the highest stable Windows x64 LGPL-shared FFmpeg archive from checksums.sha256."""
    versioned = []
    master = None
    for raw_line in str(text).splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        digest = parts[0].strip().lower()
        filename = parts[-1].lstrip('*').strip()
        if not re.fullmatch('[0-9a-f]{64}', digest):
            continue
        match = _VERSIONED_LGPL_RE.fullmatch(filename)
        if match:
            ver_tuple = tuple(int(part) for part in match.group(1).split('.'))
            versioned.append((ver_tuple, filename, digest))
        elif filename == _MASTER_LGPL_NAME:
            master = (filename, digest)
    if versioned:
        versioned.sort(reverse=True)
        _ver, filename, digest = versioned[0]
    elif master is not None:
        filename, digest = master
    else:
        raise ValueError('No Windows x64 LGPL-shared FFmpeg build was found in checksums.sha256')
    return f'{base_url.rstrip("/")}/{filename}', digest, filename


def default_lgpl_release(*, opener=None, checksums_url=BTBN_CHECKSUMS_URL, base_url=BTBN_LATEST_BASE):
    """Fetch official BtbN FFmpeg-Builds checksums.sha256 and select an LGPL-shared ZIP."""
    fetch = _https_open if opener is None else opener
    with fetch(checksums_url, timeout=30) as response:
        payload = response.read(MAX_CHECKSUMS_BYTES + 1)
    if len(payload) > MAX_CHECKSUMS_BYTES:
        raise ValueError('FFmpeg checksums manifest exceeded safety limit')
    return parse_lgpl_checksums(payload.decode('utf-8', errors='replace'), base_url=base_url)


def install(url, expected_sha256, *, confirm=input, opener=None, root=None, progress=None):
    """Download only after explicit approval; leave existing installs untouched."""
    digest, host = _validate_source(url, expected_sha256)
    root = Path(root) if root is not None else support_root()
    prompt = (f'Download FFmpeg ZIP from {host}, verify SHA-256 {digest}, and install into '
              f'{root}? No PATH changes. Type YES to continue: ')
    if confirm(prompt).strip() != 'YES':
        raise InterruptedError('FFmpeg setup cancelled before download')
    root.mkdir(parents=True, exist_ok=True)
    for _mtime, folder, bin_dir in _installed_sets(root):
        if folder.name == digest:
            return {'path': str(bin_dir), 'version': _version(bin_dir / 'ffmpeg.exe'),
                    'sha256': digest, 'already_installed': True}
    fetch = _https_open if opener is None else opener
    stage = root / ('_install-' + uuid.uuid4().hex)
    stage.mkdir(exist_ok=False)
    try:
        archive = stage / 'download.zip'
        hasher = hashlib.sha256()
        total = 0
        with fetch(url, timeout=60) as response, archive.open('xb') as output:
            headers = getattr(response, 'headers', None)
            expected_len = None
            if headers is not None:
                try:
                    raw_len = headers.get('Content-Length')
                    if raw_len:
                        expected_len = int(raw_len)
                except (TypeError, ValueError):
                    expected_len = None
            next_report = 8 * 1024 * 1024
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_ARCHIVE_BYTES:
                    raise ValueError('FFmpeg ZIP exceeds the download safety limit')
                output.write(chunk)
                hasher.update(chunk)
                if progress is not None and total >= next_report:
                    if expected_len:
                        progress(f'  Downloading FFmpeg… {total / (1024 * 1024):.1f} / {expected_len / (1024 * 1024):.1f} MB')
                    else:
                        progress(f'  Downloading FFmpeg… {total / (1024 * 1024):.1f} MB')
                    next_report += 8 * 1024 * 1024
        if hasher.hexdigest() != digest:
            raise ValueError('FFmpeg ZIP SHA-256 mismatch; installation was rejected')
        if progress is not None:
            progress('  Verifying checksum and extracting FFmpeg into private storage…')
        payload = stage / 'payload'
        payload.mkdir()
        _safe_extract(archive, payload)
        candidates = list(payload.rglob('ffmpeg.exe'))
        bin_dir = next((item.parent for item in candidates if item.with_name('ffplay.exe').is_file()), None)
        if bin_dir is None:
            raise ValueError('The verified ZIP does not contain ffmpeg.exe and ffplay.exe together')
        versions = {name: _version(bin_dir / (name + '.exe')) for name in ('ffmpeg', 'ffplay')}
        (stage / 'manifest.json').write_text(json.dumps({
            'sha256': digest, 'source_host': host, 'source_url': url, 'versions': versions,
        }, indent=2), encoding='utf-8')
        relative_bin = bin_dir.relative_to(stage)
        destination = root / digest
        index = 1
        while destination.exists():
            destination = root / (digest + ' (' + str(index) + ')')
            index += 1
        stage.rename(destination)
        stage = None
        installed_bin = destination / relative_bin
        return {'path': str(installed_bin), 'version': versions['ffmpeg'],
                'sha256': digest, 'already_installed': False}
    finally:
        if stage is not None and stage.exists():
            try:
                from send2trash import send2trash
                send2trash(str(stage))
            except Exception as exc:
                raise RuntimeError('Incomplete FFmpeg staging kept at ' + str(stage)
                                   + ' because recycling failed: ' + str(exc)) from exc


def install_default_lgpl(*, confirm=input, opener=None, root=None, progress=print):
    """Resolve the latest official BtbN Windows x64 LGPL-shared build and install it privately."""
    if progress is not None:
        progress('Checking official BtbN FFmpeg-Builds LGPL release checksums…')
    url, digest, filename = default_lgpl_release(opener=opener)
    if progress is not None:
        progress(f'Selected LGPL build: {filename}')
    return install(url, digest, confirm=confirm, opener=opener, root=root, progress=progress)


def _is_interactive_stdin():
    try:
        return bool(sys.stdin and sys.stdin.isatty())
    except Exception:
        return False


def ensure_ffmpeg_available(*, interactive=True, confirm=None, opener=None, root=None,
                            which=shutil.which, output=print):
    """Detect missing FFmpeg/FFplay on startup and offer self-bootstrapping LGPL install."""
    if os.name != 'nt':
        return bool(which('ffmpeg') and which('ffplay'))
    has_ffmpeg = bool(private_binary('ffmpeg', root) or which('ffmpeg'))
    has_ffplay = bool(private_binary('ffplay', root) or which('ffplay'))
    if has_ffmpeg and has_ffplay:
        return True
    if not interactive:
        return False
    if confirm is None:
        if not _is_interactive_stdin():
            return False
        confirm = input
    missing = [name for name, present in (('ffmpeg', has_ffmpeg), ('ffplay', has_ffplay)) if not present]
    target_root = Path(root) if root is not None else support_root()
    output(f"\nFFmpeg component(s) not found: {', '.join(missing)}.")
    output('PAFPlayer can download and install a verified LGPL FFmpeg build privately')
    output(f'(into {target_root}, with no system PATH changes).')
    try:
        answer = confirm('Install FFmpeg automatically now? [Y/n]: ').strip().casefold()
    except (EOFError, KeyboardInterrupt):
        output('FFmpeg automatic setup skipped.')
        return False
    if answer not in ('', 'y', 'yes'):
        output('FFmpeg automatic setup skipped. Run "PAFPlayer --setup-ffmpeg" anytime to install it.')
        return False
    try:
        result = install_default_lgpl(
            confirm=lambda _prompt: 'YES',
            opener=opener,
            root=target_root,
            progress=output,
        )
    except (ValueError, OSError, InterruptedError, RuntimeError, zipfile.BadZipFile,
            subprocess.SubprocessError) as exc:
        output('Automatic FFmpeg setup failed: ' + str(exc))
        output('You can retry with "PAFPlayer --setup-ffmpeg" or install FFmpeg manually on PATH.')
        return False
    output('FFmpeg ready: ' + result['version'])
    output('Private binaries: ' + result['path'])
    return True


def run_cli(arguments):
    if len(arguments) == 0:
        try:
            result = install_default_lgpl()
        except (ValueError, OSError, InterruptedError, RuntimeError, zipfile.BadZipFile,
                subprocess.SubprocessError) as exc:
            print('FFmpeg setup: ' + str(exc))
            print('Manual fallback: install FFmpeg/FFplay yourself, or pass a custom HTTPS-ZIP-URL and SHA-256.')
            return 1
        print('FFmpeg ready: ' + result['version'])
        print('Private binaries: ' + result['path'])
        print('SHA-256: ' + result['sha256'])
        return 0
    if len(arguments) != 2:
        print('Usage: PAFPlayer --setup-ffmpeg [HTTPS-ZIP-URL EXPECTED-SHA256]')
        return 2
    try:
        result = install(arguments[0], arguments[1], progress=print)
    except (ValueError, OSError, InterruptedError, RuntimeError, zipfile.BadZipFile,
            subprocess.SubprocessError) as exc:
        print('FFmpeg setup: ' + str(exc))
        print('Manual fallback: install FFmpeg/FFplay yourself, or provide a trusted ZIP URL and its SHA-256.')
        return 1
    print('FFmpeg ready: ' + result['version'])
    print('Private binaries: ' + result['path'])
    print('SHA-256: ' + result['sha256'])
    return 0
