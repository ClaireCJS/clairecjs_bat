"""Track-scoped background monitoring for live subtitle edits."""
from __future__ import annotations

import os
from pathlib import Path
import queue
import threading
import time


# These executables are dedicated or commonly used text editors. Detection is
# deliberately by process name, not window title or a claim that a given file
# is open in that editor.
TEXT_EDITOR_PROCESSES = frozenset({
    'editplus.exe', 'notepad.exe', 'notepad++.exe', 'notepad2.exe',
    'notepad3.exe', 'notepadnext.exe', 'sublime_text.exe', 'code.exe',
    'codium.exe', 'textpad.exe', 'emeditor.exe', 'ultraedit.exe',
    'uedit64.exe', 'gvim.exe', 'vim.exe', 'nvim.exe', 'wordpad.exe',
    'write.exe', 'kate.exe', 'akelpad.exe',
})


def editor_running():
    """Use Windows Toolhelp without launching a process or opening windows."""
    if os.name != 'nt':
        return False
    try:
        import ctypes
        from ctypes import wintypes
        class ProcessEntry(ctypes.Structure):
            _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD),
                        ('th32ProcessID', wintypes.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                        ('th32ModuleID', wintypes.DWORD), ('cntThreads', wintypes.DWORD),
                        ('th32ParentProcessID', wintypes.DWORD), ('pcPriClassBase', ctypes.c_long),
                        ('dwFlags', wintypes.DWORD), ('szExeFile', wintypes.WCHAR * 260)]
        kernel = ctypes.windll.kernel32
        kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        kernel.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
        kernel.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        snapshot = kernel.CreateToolhelp32Snapshot(2, 0)
        if snapshot == ctypes.c_void_p(-1).value:
            return False
        try:
            entry = ProcessEntry(); entry.dwSize = ctypes.sizeof(entry)
            found = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
            while found:
                if entry.szExeFile.casefold() in TEXT_EDITOR_PROCESSES:
                    return True
                found = kernel.Process32NextW(snapshot, ctypes.byref(entry))
        finally:
            kernel.CloseHandle(snapshot)
    except (AttributeError, OSError, ValueError):
        return False
    return False


def _path_key(path):
    return os.path.normcase(os.path.abspath(os.fspath(path)))


def file_revision(path):
    stat = Path(path).stat()
    return (_path_key(path), stat.st_mtime_ns, stat.st_size, getattr(stat, 'st_ino', 0))


class LiveLyricsMonitor:
    """Detect external saves in the background and accept direct editor saves.

    `resolve` returns (path, format) for the current effective sidecar, and
    `read` and `parse` are the player's existing lyric-loading functions.
    Results are queued for the playback owner; this worker never mutates UI.
    """
    def __init__(self, resolve, read, parse, *, running=editor_running, interval=2.0):
        self.resolve = resolve; self.read = read; self.parse = parse
        self.running = running; self.interval = interval
        self.results = queue.Queue(); self._notices = queue.Queue()
        self._wake = threading.Event(); self._stopped = threading.Event()
        self._revision = None; self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True, name='paf-live-lyrics')
        self._thread.start()
        return self

    def close(self):
        self._stopped.set(); self._wake.set()

    def notify_saved(self, path, text):
        if not self._stopped.is_set():
            self._notices.put((Path(path), str(text))); self._wake.set()

    def _direct(self, path, text):
        selected = self.resolve()
        if not selected or _path_key(path) != _path_key(selected[0]):
            return
        entries = self.parse(text, selected[1])
        if entries:
            self.results.put((path, entries, text))

    def _scan(self):
        if not self.running():
            return
        selected = self.resolve()
        if not selected:
            return
        path, format_hint = selected
        try:
            before = file_revision(path)
            if before == self._revision:
                return
            text = self.read(path)
            after = file_revision(path)
            if before != after:
                return  # A write is still underway; retry on the next pass.
            entries = self.parse(text, format_hint)
            if entries:
                self._revision = after
                self.results.put((path, entries, text))
        except (OSError, UnicodeError, ValueError):
            return  # Keep the last good timeline and retry on the next pass.

    def _run(self):
        next_scan = time.monotonic()
        while not self._stopped.is_set():
            while True:
                try: path, text = self._notices.get_nowait()
                except queue.Empty: break
                try: self._direct(path, text)
                except (OSError, UnicodeError, ValueError): pass
            now = time.monotonic()
            if now >= next_scan:
                self._scan()
                next_scan = time.monotonic() + self.interval
            self._wake.clear()
            # Re-check the queue after clearing to avoid losing a concurrent wake.
            if not self._notices.empty() or self._stopped.is_set():
                continue
            self._wake.wait(max(0.0, next_scan - time.monotonic()))
