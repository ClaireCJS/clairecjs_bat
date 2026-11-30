"""Application-owned runtime storage; independent of the invoking shell's folder."""
import errno
import filecmp
from functools import lru_cache
import hashlib
import logging
import os
from pathlib import Path
import shutil
import tempfile
import threading
import uuid


def runtime_root():
    directory = Path(__file__.split('::', 1)[0]).resolve().parent
    if directory.name == 'src': directory = directory.parent
    return directory / 'runtime'


def runtime_cache_root(appdir=None):
    """Use the OS temp directory for disposable playback caches."""
    directory = runtime_root().parent if appdir is None else Path(appdir).resolve()
    return _prepare_cache_root(directory, Path(tempfile.gettempdir()).resolve())


@lru_cache(maxsize=32)
def _prepare_cache_root(directory, temp):
    identity = hashlib.sha256(os.fsencode(os.path.normcase(directory))).hexdigest()[:16]
    target = temp / 'PAFPlayer' / 'runtime-cache' / identity
    source = directory / 'runtime' / 'cache'
    if target.resolve() != target:
        raise OSError(f'Linked PAFPlayer cache destination: {target}')
    if not source.is_dir():
        return target
    try:
        if source.resolve() != source:
            raise OSError(f'Linked legacy cache directory: {source}')
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            try:
                source.rename(target)
                return target
            except OSError:
                # Another instance, a different volume, or an open file can
                # prevent a single rename. Do the slower work off the audio path.
                if not source.exists():
                    return target
        threading.Thread(target=_merge_legacy_cache, args=(source, target),
                         name='paf-runtime-cache-migration', daemon=True).start()
    except OSError as error:
        logging.getLogger(__name__).warning('Could not migrate PAFPlayer runtime cache: %s', error)
    return target


def _merge_legacy_cache(source, target):
    try:
        _merge_cache_directory(source, target)
        # A previous player version may still be writing into the old path.
        # Recycle the directory only after all its entries have been moved.
        def walk_error(error):
            raise error

        if not any(files for _, _, files in os.walk(source, onerror=walk_error)):
            _recycle_cache_path(source)
    except (OSError, ImportError) as error:
        logging.getLogger(__name__).warning('PAFPlayer runtime cache migration will retry on next launch: %s', error)


def _numbered_cache_path(path, index):
    return path.with_name(f'{path.stem} ({index}){path.suffix}') if index else path


def _merge_cache_directory(source, target):
    if source.resolve() != source or target.resolve() != target:
        raise OSError(f'Linked cache path during migration: {source} → {target}')
    target.mkdir(exist_ok=True)
    for entry in source.iterdir():
        if entry.resolve() != entry:
            raise OSError(f'Linked legacy cache entry: {entry}')
        destination = target / entry.name
        if entry.is_dir():
            number = 0
            while destination.exists() and not destination.is_dir():
                number += 1
                destination = _numbered_cache_path(target / entry.name, number)
            _merge_cache_directory(entry, destination)
        elif entry.is_file():
            _move_cache_file(entry, destination)
        else:
            raise OSError(f'Unsupported cache entry: {entry}')


def _publish_cache_file(source, destination):
    """Move a completed file into place without overwriting another cache entry."""
    number = 0
    while True:
        candidate = _numbered_cache_path(destination, number)
        try:
            if os.name == 'nt':
                source.rename(candidate)
            else:
                os.link(source, candidate)
                _recycle_cache_path(source)
            return
        except FileExistsError:
            number += 1


def _move_cache_file(source, destination):
    try:
        _publish_cache_file(source, destination)
        return
    except OSError as error:
        if error.errno != errno.EXDEV and getattr(error, 'winerror', None) != 17:
            raise

    before = source.stat()
    stage = destination.with_name(f'.paf-cache-{uuid.uuid4().hex}.partial')
    with source.open('rb') as original, stage.open('xb') as copy:
        shutil.copyfileobj(original, copy)
    shutil.copystat(source, stage)
    if not filecmp.cmp(source, stage, shallow=False) or source.stat().st_mtime_ns != before.st_mtime_ns:
        raise OSError(f'Could not verify copied PAFPlayer cache file: {source}')
    _publish_cache_file(stage, destination)
    _recycle_cache_path(source)


def _recycle_cache_path(path):
    if os.name != 'nt':
        from send2trash import send2trash
        send2trash(str(path))
        return

    # Windows' older shell delete API can permanently remove a file when the
    # bin is unavailable. IFileOperation has an explicit recycle-only flag.
    import ctypes as ct
    from ctypes import wintypes

    def guid(value):
        return (ct.c_ubyte * 16).from_buffer_copy(uuid.UUID(value).bytes_le)

    def method(interface, slot, result_type, *parameter_types):
        vtable = ct.cast(interface, ct.POINTER(ct.POINTER(ct.c_void_p))).contents
        return ct.WINFUNCTYPE(result_type, ct.c_void_p, *parameter_types)(vtable[slot])

    ole = ct.OleDLL('ole32')
    shell = ct.OleDLL('shell32')
    ole.CoUninitialize.restype = None
    operation = ct.c_void_p()
    item = ct.c_void_p()
    aborted = wintypes.BOOL()
    ole.CoInitializeEx(None, 2)  # COINIT_APARTMENTTHREADED
    try:
        ole.CoCreateInstance(
            guid('3ad05575-8857-4850-9277-11b85bdb8e09'), None, 1,  # CLSCTX_INPROC_SERVER
            guid('947aab5f-0a5c-4c13-b4d6-4bf7836fc9f8'), ct.byref(operation),
        )
        shell.SHCreateItemFromParsingName(
            ct.c_wchar_p(str(path)), None, guid('43826d1e-e718-42ee-bc55-a1e261c37bfe'),
            ct.byref(item),
        )
        recycle_only = 0x00080000  # FOFX_RECYCLEONDELETE
        no_ui = 0x0004 | 0x0010 | 0x0400 | 0x00100000  # SILENT, NOCONFIRMATION, NOERRORUI, EARLYFAILURE
        method(operation, 5, ct.HRESULT, wintypes.DWORD)(operation, recycle_only | no_ui)  # SetOperationFlags
        method(operation, 18, ct.HRESULT, ct.c_void_p, ct.c_void_p)(operation, item, None)  # DeleteItem
        method(operation, 21, ct.HRESULT)(operation)  # PerformOperations
        method(operation, 22, ct.HRESULT, ct.POINTER(wintypes.BOOL))(operation, ct.byref(aborted))
        if aborted.value or path.exists():
            raise OSError(f'Windows could not recycle {path}')
    finally:
        if item:
            method(item, 2, wintypes.ULONG)(item)  # IUnknown::Release
        if operation:
            method(operation, 2, wintypes.ULONG)(operation)
        ole.CoUninitialize()


def helper_directory():
    return runtime_root() / 'clairecjs_utils'


def migrate_flat_helpers(appdir=None):
    """Move known legacy downloads under runtime, preserving every collision."""
    directory = Path(appdir).resolve() if appdir is not None else runtime_root().parent
    target = directory / 'runtime' / 'clairecjs_utils'
    moved = []
    for source in sorted(directory.glob('claire_*.py')):
        if not source.is_file(): continue
        target.mkdir(parents=True, exist_ok=True)
        destination = target / source.name
        if destination.exists():
            # Retain the original runtime file and the legacy copy.
            archive = target / 'legacy'; archive.mkdir(exist_ok=True)
            destination = archive / source.name; index = 0
            while destination.exists():
                index += 1; destination = archive / (source.stem + f' ({index})' + source.suffix)
        source.rename(destination)
        moved.append((str(source), str(destination)))
    return moved
