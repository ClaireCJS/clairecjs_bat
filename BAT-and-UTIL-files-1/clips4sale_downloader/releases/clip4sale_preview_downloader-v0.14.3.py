#!/usr/bin/env python3
"""Download public Clips4Sale previews, with deliberate folder selection and pacing.

Python 3.10+. See README.md for installation, examples, and site limitations.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager, nullcontext
import ctypes
import difflib
import hashlib
import html
import io
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import unicodedata
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from html.parser import HTMLParser
from typing import Any
from urllib.parse import parse_qsl, unquote, urlencode, urljoin, urlsplit, urlunsplit

CLAIRE_PARENT = Path(r"C:\new\p")
DEFAULT_DESTINATION = CLAIRE_PARENT / "clips4sale_previews"
# Keep this table easy to edit between sessions. Keys are matched anywhere in
# the normalized category name; values are filename prefixes.
CATEGORY_PREFIXES = {
    "small penis humiliation": "sph",
    "cuckolding": "cuck",
    "chastity": "ch",
}
FORBIDDEN_CATEGORIES = {
    "sounding", "farting", "belching", "scat", "feces", "faeces", "poo",
    "poop", "urine", "urination", "pee", "piss", "vomit", "vomiting",
}
VERSION = "0.14.3"
_ORIGINAL_CONSOLE_TITLE: str | None = None


def set_console_title(text: str) -> None:
    """Set the current console title without disturbing other windows."""
    global _ORIGINAL_CONSOLE_TITLE
    if os.name == "nt":
        try:
            user32 = ctypes.windll.kernel32
            if _ORIGINAL_CONSOLE_TITLE is None:
                length = user32.GetConsoleTitleLengthW()
                buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetConsoleTitleW(buffer, length + 1)
                _ORIGINAL_CONSOLE_TITLE = buffer.value
            user32.SetConsoleTitleW(str(text))
            return
        except (AttributeError, OSError):
            pass
    if sys.stdout.isatty():
        print(f"\x1b]0;{text}\x07", end="", flush=True)


def restore_console_title() -> None:
    global _ORIGINAL_CONSOLE_TITLE
    if _ORIGINAL_CONSOLE_TITLE is not None:
        original = _ORIGINAL_CONSOLE_TITLE
        _ORIGINAL_CONSOLE_TITLE = None
        set_console_title(original)


def _pid_uses_profile(pid: int, profile: Path | None) -> bool:
    if not pid or profile is None:
        return False
    try:
        import psutil
        command = psutil.Process(int(pid)).cmdline()
    except Exception:
        return False
    try:
        wanted = os.path.normcase(str(Path(profile).resolve()))
    except OSError:
        wanted = os.path.normcase(str(Path(profile).absolute()))
    for index, argument in enumerate(command):
        value = None
        if str(argument).startswith("--user-data-dir="):
            value = str(argument).split("=", 1)[1]
        elif argument == "--user-data-dir" and index + 1 < len(command):
            value = str(command[index + 1])
        if value:
            try:
                actual = os.path.normcase(str(Path(value).expanduser().resolve()))
            except OSError:
                actual = os.path.normcase(str(Path(value).expanduser().absolute()))
            if actual == wanted:
                return True
    return False


def protect_foreground_focus(profile: Path | None = None, *, browser_pid: int | None = None,
                             seconds: float = 20.0) -> None:
    """Restore focus if this downloader's newly opened browser takes it.

    The guard is deliberately short-lived. It handles automatic launch/tab
    activation without fighting the user when they later select the browser to
    log in or inspect it.
    """
    if os.name != "nt":
        return
    try:
        user32 = ctypes.windll.user32
        from ctypes import wintypes
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        user32.IsWindow.argtypes = (wintypes.HWND,)
        user32.IsWindow.restype = wintypes.BOOL
        user32.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
        user32.SetForegroundWindow.argtypes = (wintypes.HWND,)
        original = int(user32.GetForegroundWindow() or 0)
    except (AttributeError, OSError):
        return
    if not original:
        return

    def monitor():
        deadline = time.monotonic() + max(0.5, float(seconds))
        last_user_window = original
        while time.monotonic() < deadline:
            time.sleep(0.05)
            try:
                foreground = int(user32.GetForegroundWindow() or 0)
                if not foreground:
                    continue
                pid = wintypes.DWORD()
                foreground_thread = user32.GetWindowThreadProcessId(foreground, ctypes.byref(pid))
                owns_window = (browser_pid is not None and int(pid.value) == int(browser_pid))
                if not owns_window:
                    owns_window = _pid_uses_profile(int(pid.value), profile)
                if not owns_window:
                    # If the user changes applications during browser startup,
                    # that newest user-selected window becomes the restore target.
                    last_user_window = foreground
                    continue
                if not user32.IsWindow(last_user_window):
                    continue
                # SW_MINIMIZE keeps the downloader browser out of the way even
                # when Chromium ignores --start-minimized on a warm profile.
                user32.ShowWindow(foreground, 6)
                current_thread = ctypes.windll.kernel32.GetCurrentThreadId()
                attached = bool(foreground_thread and
                                user32.AttachThreadInput(current_thread, foreground_thread, True))
                try:
                    user32.SetForegroundWindow(last_user_window)
                finally:
                    if attached:
                        user32.AttachThreadInput(current_thread, foreground_thread, False)
            except (AttributeError, OSError):
                return

    threading.Thread(target=monitor, name="c4sdl-focus-guard", daemon=True).start()


def minimized_startupinfo():
    """Ask Windows to create a GUI browser minimized without activation."""
    if os.name != "nt":
        return None
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 7  # SW_SHOWMINNOACTIVE
    return startup
RESTART_EXIT_CODE = 75
BROWSER_RECOVERY_ENV = "C4SDL_BROWSER_RECOVERY"


def browser_closed_error(exc: BaseException) -> bool:
    text = str(exc).casefold()
    return ("target page, context or browser has been closed" in text
            or "page has been closed" in text
            or "browser has been closed" in text
            or "context has been closed" in text)
RESTART_OUTPUT_ENV = "C4SDL_RESTART_OUTPUT"
_RELEASE_ROOT = Path(__file__).resolve().parent
TOOL_ROOT = _RELEASE_ROOT.parent if _RELEASE_ROOT.name.casefold() == 'releases' else _RELEASE_ROOT
if str(TOOL_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOL_ROOT))
CONFIG_ROOT = TOOL_ROOT / "config"
CONFIG_PATH = CONFIG_ROOT / "clips4sale_downloader.json"
PRIVATE_ROOT = TOOL_ROOT / "private"
TEMP_PROFILE_ROOT = Path(tempfile.gettempdir()) / "clips4sale_downloader"
DEFAULT_DATABASE_NAME = "clips4sale.db"
APP_DATA_ROOT = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming")) / "Clips4SaleDownloader"
DEFAULT_PROFILE_DIR = APP_DATA_ROOT / "browser-profile"
LEGACY_DEFAULT_PROFILE_DIR = TEMP_PROFILE_ROOT / "browser-profile"
HISTORY_ROOT = PRIVATE_ROOT / "history"
BROWSER_REGISTRY = HISTORY_ROOT / "downloader-browser-processes.json"
ACTIVE_RUN_REGISTRY = HISTORY_ROOT / "active-runs.json"
_QUEUE_LEASES = {}
_QUEUE_TOKEN = uuid.uuid4().hex
_QUEUE_CLAIMED = False


def process_start_time(pid: int) -> float | None:
    """Return process creation seconds from the Windows kernel, when available."""
    if os.name != 'nt':
        return None
    try:
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        handle = kernel.OpenProcess(0x0400, False, int(pid))  # PROCESS_QUERY_INFORMATION
        if not handle:
            return None
        creation = wintypes.FILETIME()
        exit_time = wintypes.FILETIME()
        kernel_time = wintypes.FILETIME()
        user_time = wintypes.FILETIME()
        try:
            ok = kernel.GetProcessTimes(handle, ctypes.byref(creation), ctypes.byref(exit_time),
                                        ctypes.byref(kernel_time), ctypes.byref(user_time))
            if not ok:
                return None
            ticks = (creation.dwHighDateTime << 32) | creation.dwLowDateTime
            return ticks / 10_000_000
        finally:
            kernel.CloseHandle(handle)
    except (AttributeError, OSError, ValueError):
        return None


def queue_connection():
    HISTORY_ROOT.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(HISTORY_ROOT / 'queue-ownership.db'), timeout=30)
    connection.execute('CREATE TABLE IF NOT EXISTS owners '
                       '(scope TEXT PRIMARY KEY, pid INTEGER, token TEXT, state TEXT)')
    columns = {row[1] for row in connection.execute('PRAGMA table_info(owners)')}
    if 'process_started' not in columns:
        connection.execute('ALTER TABLE owners ADD COLUMN process_started REAL')
    return connection


def queue_owner(scope):
    connection = queue_connection()
    try:
        row = connection.execute('SELECT pid, token, state, process_started FROM owners WHERE scope=?', (scope,)).fetchone()
        if row and row[2] == 'reserved':
            lease = acquire_profile_lease(queue_lease_path(scope))
            if lease is not None:
                release_profile_lease(lease)
                with connection:
                    connection.execute("UPDATE owners SET state='released' WHERE scope=? AND token=?",
                                       (scope, row[1]))
                return None
        return row
    finally:
        connection.close()


def queue_transferred_elsewhere(scope):
    owner = queue_owner(scope)
    return owner is not None and owner[1] != _QUEUE_TOKEN


def claim_queue_job(scope, takeover=False):
    global _QUEUE_CLAIMED
    connection = queue_connection()
    try:
        with connection:
            connection.execute('BEGIN IMMEDIATE')
            owner = connection.execute('SELECT pid, token, state, process_started FROM owners WHERE scope=?', (scope,)).fetchone()
            if owner and owner[2] == 'reserved':
                probe = acquire_profile_lease(queue_lease_path(scope))
                if probe is not None:
                    release_profile_lease(probe)
                    connection.execute("UPDATE owners SET state='released' WHERE scope=?", (scope,))
                    owner = None
            if (not takeover and owner and owner[1] != _QUEUE_TOKEN
                    and owner[2] == 'reserved'):
                return False
            connection.execute('INSERT OR REPLACE INTO owners '
                               '(scope,pid,token,state,process_started) VALUES (?, ?, ?, ?, ?)',
                               (scope, os.getpid(), _QUEUE_TOKEN, 'reserved', process_start_time(os.getpid())))
            _QUEUE_CLAIMED = True
        return True
    finally:
        connection.close()


def queue_lease_path(scope_key: str) -> Path:
    return HISTORY_ROOT / 'queue-locks' / hashlib.sha256(scope_key.encode()).hexdigest()


def job_is_reserved(scope_key: str) -> bool:
    owner = queue_owner(scope_key)
    if owner is not None:
        return owner[2] == 'reserved' and DownloadDatabase._pid_alive(owner[0])
    if scope_key in _QUEUE_LEASES:
        return True
    lease = acquire_profile_lease(queue_lease_path(scope_key))
    if lease is None:
        return True
    release_profile_lease(lease)
    return False


def reserve_job_selection(rows):
    selected = []
    always_takeover = False  # Applies only to this selection, never to later menus.
    for row in rows:
        key = row['scope_key']
        takeover = False
        if row.get('status') in {'queued', 'running'} or job_is_reserved(key):
            print(f"⏳ {row['listing_url']}: already {row.get('status', 'reserved')} in another instance.")
            if always_takeover:
                takeover = True
                print('↪️ A=Always is active for the remaining selected jobs.')
            else:
                answer = job_menu_input('Run/requeue this job here? [Y]es / [N]o / [A]lways for this selection: ').strip().casefold()
                if answer not in {'y', 'yes', 'a', 'always'}:
                    continue
                always_takeover = answer in {'a', 'always'}
                takeover = True
        lease = acquire_profile_lease(queue_lease_path(key))
        if lease is None and not takeover:
            if always_takeover:
                takeover = True
            else:
                answer = job_menu_input('Another instance reserved it. Run/requeue here? [Y]es / [N]o / [A]lways for this selection: ').strip().casefold()
                always_takeover = answer in {'a', 'always'}
                takeover = answer in {'y', 'yes', 'a', 'always'}
            if not takeover:
                continue
        if not claim_queue_job(key, takeover):
            release_profile_lease(lease)
            print('Another instance just reserved this job. Refresh and select it again to transfer it.')
            continue
        _QUEUE_LEASES[key] = lease
        selected.append(row)
    return selected


def release_queued_job(row):
    connection = queue_connection()
    try:
        with connection:
            connection.execute("UPDATE owners SET state='released' WHERE scope=? AND token=?",
                               (row['scope_key'], _QUEUE_TOKEN))
    finally:
        connection.close()
    release_profile_lease(_QUEUE_LEASES.pop(row['scope_key'], None))


def active_run_scopes() -> set[str]:
    try:
        entries = json.loads(ACTIVE_RUN_REGISTRY.read_text(encoding="utf-8")) if ACTIVE_RUN_REGISTRY.is_file() else []
    except (OSError, json.JSONDecodeError):
        entries = []
    live = []
    scopes = set()
    for item in entries if isinstance(entries, list) else []:
        if isinstance(item, dict) and item.get("scope_key") and DownloadDatabase._pid_alive(item.get("pid")):
            live.append(item)
            scopes.add(str(item["scope_key"]))
    try:
        ACTIVE_RUN_REGISTRY.parent.mkdir(parents=True, exist_ok=True)
        atomic_json_write(ACTIVE_RUN_REGISTRY, live)
    except OSError:
        pass
    return scopes


def register_active_run(scope_key: str, run_id: str) -> None:
    try:
        entries = json.loads(ACTIVE_RUN_REGISTRY.read_text(encoding="utf-8")) if ACTIVE_RUN_REGISTRY.is_file() else []
    except (OSError, json.JSONDecodeError):
        entries = []
    entries = [item for item in entries if isinstance(item, dict) and item.get("pid") != os.getpid()]
    entries.append({"pid": os.getpid(), "run_id": run_id, "scope_key": scope_key,
                    "started": datetime.now().isoformat(timespec="seconds")})
    ACTIVE_RUN_REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    atomic_json_write(ACTIVE_RUN_REGISTRY, entries)


def unregister_active_run(run_id: str) -> None:
    try:
        entries = json.loads(ACTIVE_RUN_REGISTRY.read_text(encoding="utf-8"))
        entries = [item for item in entries if not (isinstance(item, dict) and item.get("run_id") == run_id)]
        atomic_json_write(ACTIVE_RUN_REGISTRY, entries)
    except (OSError, json.JSONDecodeError):
        pass


def atomic_json_write(path: Path, value: Any) -> None:
    """Replace a small state file atomically so power loss cannot truncate it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)
PRIVATE_DATABASE_PATH = HISTORY_ROOT / "clips4sale-downloads.db"
PRIVATE_REPORT_ROOT = HISTORY_ROOT / "reports"
DATABASE_BACKUP_ROOT = HISTORY_ROOT / "backups"
# Import earlier shared ledgers once so moving history into the portable tool
# tree does not forget already-downloaded clips. The old databases are read only.
LEGACY_APPDATA_DATABASE_PATH = APP_DATA_ROOT / "history" / "clips4sale-downloads.db"
LEGACY_TEMP_DATABASE_PATH = TEMP_PROFILE_ROOT / "history" / "clips4sale-downloads.db"
LEGACY_PRIVATE_DATA_ROOT = (Path(r"C:\BAT\private") if Path(r"C:\BAT\private").is_dir()
                            else Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming"))
                            / "Clips4SaleDownloader") / "clips4sale_downloader"
LEGACY_PRIVATE_DATABASE_PATH = LEGACY_PRIVATE_DATA_ROOT / "clips4sale-downloads.db"
LOG_DIRECTORY = Path(r"C:\logs\c4sdl")
DEFAULT_MEDIA_RETRIES = 1
RESCAN_KNOWN_STREAK = 5
PROFILE_FALLBACK_ROOT = ".browser-profile-runs"
PROFILE_SNAPSHOT_ROOT = ".browser-profile-snapshots"
PROFILE_SNAPSHOT_MARKER = ".c4sdl-login-copy.json"
PROFILE_RUN_MARKER = ".c4sdl-run-profile.json"
PROFILE_CLEANUP_STATE = ".browser-profile-cleanup.json"
PROFILE_CLEANUP_COMPLETE_STATUSES = {
    "complete", "complete-with-errors", "planned", "planned-with-errors",
}
# Chromium/Chrome versions use Singleton* markers, while the older downloader
# used a plain lockfile. Treat every one of them as busy before attempting a
# persistent launch; a second launcher must clone the login-bearing profile.
PROFILE_LOCK_NAMES = ("SingletonLock", "SingletonSocket", "SingletonCookie", "lockfile", "LOCK")
BROWSER_LAUNCH_TIMEOUT_MS = 30_000
SHARED_BROWSER_REUSE_BUDGET_SECONDS = 8.0
SHARED_BROWSER_CONNECT_TIMEOUT_MS = 1_500
PROFILE_CLONE_TIMEOUT_SECONDS = 30.0
PROFILE_DATABASE_TIMEOUT_SECONDS = 5.0
DATABASE_BACKUP_REUSE_SECONDS = 24 * 60 * 60
VIDEO_PAUSE_RANGE = (0.40, 4.20)
REUSED_VIDEO_PAUSE_RANGE = (1.00, 5.00)
FIVE_VIDEO_PAUSE_RANGE = (1.20, 7.30)
LONG_VIDEO_PAUSE_RANGE = (3.30, 13.70)
DEFAULT_SHARED_PACING_RANGE = (0.65, 1.75)
DEFAULT_IMAGE_HASH_DISTANCE = 18
PROFILE_COPY_IGNORES = {
    "SingletonCookie", "SingletonLock", "SingletonSocket", "DevToolsActivePort",
    "LOCK", "lockfile", "Cache", "Code Cache", "GPUCache", "GrShaderCache",
    "ShaderCache", "Crashpad", "BrowserMetrics",
}
PROFILE_SQLITE_SIDECARS = ("-wal", "-shm", "-journal")
# Only these per-profile paths carry the settings/cookies/origin storage used
# for login. History, metrics databases, extensions, and component caches are
# deliberately not part of a concurrent downloader's startup.
PROFILE_LOGIN_PATHS = ("Preferences", "Secure Preferences", "Network/Cookies", "Cookies",
                       "Local Storage", "Session Storage", "IndexedDB")
CLIP_PATH = re.compile(r"/(?:[a-z]{2}/)?studio/(\d+)/(\d+)(?:/|$)")
QUALITY_TOKEN = r"(?:8k|4k|uhd|fhd|full\s*hd|hd|sd|mobile|\d{3,4}p|\d{3,4}\s*[x×]\s*\d{3,4}|mp4|wmv|mov|avi|webm)"
QUALITY_TRAILER = r"(?:\s+(?:version|format|file\s+version))?"
QUALITY_SUFFIX = re.compile(
    rf"(?:\s*[-_–—|,:]\s*|\s+|\s*[\[(]){QUALITY_TOKEN}{QUALITY_TRAILER}[\])]?$", re.I)
VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov", ".m4v", ".wmv", ".avi", ".ogv"}
IMAGE_EXTENSIONS = {".gif", ".jpg", ".jpeg", ".png", ".webp", ".avif"}
EMOJI_RE = re.compile(r"[🌈📁📍✨📦✏❌⚠↩✅🧭🏷🎬🧪📥⏳🗃🧹♻🛟🔐🌐🔒🖥💾⚡🔁]\ufe0f?")

DEFAULT_CONFIG = {
    "schema_version": 1,
    "browser": "chrome",
    "scroll_delay": 2.0,
    "stable_rounds": 8,
    "max_scrolls": 2000,
    "page_delay": 2.0,
    "fallback_wait": 30.0,
    "media_retries": DEFAULT_MEDIA_RETRIES,
    "rescan_known_streak": RESCAN_KNOWN_STREAK,
    "shared_pacing": {
        "minimum_seconds": DEFAULT_SHARED_PACING_RANGE[0],
        "maximum_seconds": DEFAULT_SHARED_PACING_RANGE[1],
    },
    "image_similarity_hamming": DEFAULT_IMAGE_HASH_DISTANCE,
    "daily_doctor": True,
    "browser_profile_cleanup": {
        "enabled": True,
        "interval_hours": 24,
        "maximum_age_days": 21,
    },
    "completion_notification": False,
    "category_prefixes": dict(CATEGORY_PREFIXES),
}


def _merged_config(data: Any) -> dict:
    """Merge a portable JSON config with defaults while preserving new keys."""
    result = json.loads(json.dumps(DEFAULT_CONFIG))
    if not isinstance(data, dict):
        return result
    for key, value in data.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key].update(value)
        else:
            result[key] = value
    return result


def load_config(*, create: bool = False) -> dict:
    """Read the public portable config; create it only for a real invocation."""
    if CONFIG_PATH.is_file():
        try:
            return _merged_config(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as exc:
            raise DownloadError(f"Could not read portable config {CONFIG_PATH}: {exc}") from exc
    config = _merged_config({})
    if create:
        CONFIG_ROOT.mkdir(parents=True, exist_ok=True)
        try:
            with CONFIG_PATH.open("x", encoding="utf-8") as stream:
                json.dump(config, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
        except FileExistsError:
            return load_config(create=False)
    return config


def save_config(config: dict) -> None:
    """Write public portable settings atomically without dropping other keys."""
    CONFIG_ROOT.mkdir(parents=True, exist_ok=True)
    temporary = CONFIG_PATH.with_name(CONFIG_PATH.name + '.tmp')
    with temporary.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(config, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(CONFIG_PATH)


def terminal_text(text: str, stream=None) -> str:
    """Keep emoji on capable terminals while avoiding cp1252 crashes on older consoles."""
    stream = stream or sys.stdout
    encoding = getattr(stream, "encoding", None) or "utf-8"
    try:
        text.encode(encoding)
    except (LookupError, UnicodeEncodeError):
        return EMOJI_RE.sub("", text)
    return text


def clock_stamp(value: datetime | None = None) -> str:
    """Return a compact local 12-hour clock stamp for activity log lines."""
    stamp = (value or datetime.now()).strftime("%I:%M%p")
    return stamp.lstrip("0")


def success_stamp(value: datetime | None = None) -> str:
    """Bright success marker and distinct darker-gold timestamp connectors."""
    stamp = clock_stamp(value)
    match = re.fullmatch(r'(.*?)(AM|PM)', stamp)
    clock, meridiem = match.groups() if match else (stamp, '')
    return (f'\x1b[92m🧁✅Success!✅🧁\x1b[0m '
            f'\x1b[38;5;178mat\x1b[0m \x1b[93m{clock}\x1b[0m'
            f'\x1b[38;5;178m{meridiem}\x1b[0m')


class DownloadError(RuntimeError):
    pass


class SiteBlocked(DownloadError):
    pass


class RestartRequested(BaseException):
    """Internal control-flow signal raised only at a safe restart boundary."""

    pass


class SafeStopRequested(BaseException):
    """Stop at a safe checkpoint without recording a media failure."""

    pass


def clean_title(title: str) -> str:
    title = unicodedata.normalize("NFKC", html.unescape(title)).strip()
    while True:
        shorter = QUALITY_SUFFIX.sub("", title).strip(" -_–—|,:")
        if shorter == title or not shorter:
            return title
        title = shorter


def title_key(title: str) -> str:
    text = unicodedata.normalize('NFKC', html.unescape(title)).casefold()
    # Quality labels can occur inside a title's parentheses, before language
    # or category text. Preserve Part/Full, language and other edition details.
    text = re.sub(rf'(?<!\w){QUALITY_TOKEN}{QUALITY_TRAILER}(?!\w)', ' ', text, flags=re.I)
    return re.sub(r'\s+', ' ', re.sub(r'[\[\]()_–—|,:-]+', ' ', text)).strip()


def category_prefix(category: str) -> str:
    normalized = re.sub(r"\s+", " ", str(category or "")).strip().casefold()
    for name, prefix in CATEGORY_PREFIXES.items():
        if str(name).strip().casefold() in normalized:
            return safe_filename(str(prefix).strip())
    return ""


def forbidden_category(category: str) -> str | None:
    normalized = re.sub(r"\s+", " ", str(category or "")).strip().casefold()
    return next((term for term in FORBIDDEN_CATEGORIES if term in normalized), None)


def clip_category_name(listing_category: str, raw: dict) -> str:
    """Use the primary/first clip category for every form of full-studio URL."""
    listing_key = re.sub(r"[\s_-]+", "", str(listing_category or "")).casefold()
    if listing_key not in {"", "all", "allcategories"}:
        return str(listing_category or "").strip()

    def name(value):
        if isinstance(value, dict):
            value = (value.get("name") or value.get("title") or value.get("category_name")
                     or value.get("category"))
        if not isinstance(value, str) or value.strip().isdigit():
            return ""
        return re.sub(r"\s+", " ", html.unescape(value).replace("-", " ")).strip().title()

    # The site's canonical primary field is category_name. Its
    # related_category_links are secondary categories, not the studio catalog.
    for key in ("primary_category", "primaryCategory", "category_name", "categoryName", "category"):
        found = name(raw.get(key))
        if found:
            return found
    primary_id = str(raw.get("primary_category_id") or raw.get("primaryCategoryId")
                     or raw.get("categoryId") or raw.get("category_id") or "")
    for key in ("categories", "category", "related_category_links"):
        values = raw.get(key)
        if not isinstance(values, list):
            continue
        primary = [value for value in values if isinstance(value, dict) and
                   (value.get("primary") is True or value.get("is_primary") is True
                    or value.get("isPrimary") is True
                    or (primary_id and str(value.get("id")) == primary_id))]
        for value in [*primary, *values]:
            found = name(value)
            if found:
                return found
    category_link = re.search(r"/Cat([1-9]\d*)-([^/]+)", str(raw.get("category_link") or ""), re.I)
    return name(unquote(category_link[2])) if category_link else "Uncategorized"


def quality_score(raw: dict) -> tuple[int, int, float]:
    text = " ".join(str(raw.get(k) or "") for k in
                    ("screen_size", "resolution", "resolution_text"))
    if not re.search(r"\d{3,4}p|\d+\s*[x×]\s*\d+|\b(?:8k|4k|uhd|fhd|hd|sd)\b", text, re.I):
        text = str(raw.get("title") or "")
    heights, areas = [], []
    for width, height in re.findall(r"(\d{3,5})\s*[x×]\s*(\d{3,5})", text, re.I):
        w, h = int(width), int(height)
        heights.append(min(w, h))
        areas.append(w * h)
    heights.extend(int(n) for n in re.findall(r"(?<!\d)(\d{3,4})p\b", text, re.I))
    for pattern, height in ((r"\b8k\b", 4320), (r"\b(?:4k|uhd)\b", 2160),
                            (r"\b(?:fhd|full\s*hd)\b", 1080), (r"\bhd\b", 720),
                            (r"\bsd\b", 480), (r"\bmobile(?:\s+version)?\b", 360)):
        if re.search(pattern, text, re.I):
            heights.append(height)
    try:
        size = float(raw.get("size_mb") or raw.get("size") or 0)
    except (ValueError, TypeError):
        size = 0
    return max(heights, default=0), max(areas, default=0), size


def safe_filename(text: str) -> str:
    text = unicodedata.normalize("NFKC", html.unescape(text))
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]', "_", text)
    text = re.sub(r"\s+", " ", text).strip(" .") or "Untitled"
    if re.match(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", text, re.I):
        text = "_" + text
    return text


def collision_path(path: Path) -> Path:
    """Preserve existing items; suffix goes immediately before the final extension."""
    candidate, n = path, 1
    while candidate.exists():
        candidate = path.with_name(f"{path.stem} ({n}){path.suffix}")
        n += 1
    return candidate


def write_new_json(path: Path, data: Any) -> Path:
    while True:
        target = collision_path(path)
        try:
            with target.open("x", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")
            return target
        except FileExistsError:
            continue


def select_destination(requested: Path | None, input_fn=input) -> Path:
    """Require an explicit destination, including an interactive custom path."""
    choices = [Path.cwd().resolve()]
    claire_default = (os.environ.get("USERNAME", "").strip().casefold() == "claire"
                      and CLAIRE_PARENT.is_dir())
    # Keep the current folder as the first numbered choice for compatibility,
    # but make Claire's destination the Enter/default action for Claire.
    for folder in (DEFAULT_DESTINATION if claire_default else None, requested):
        if folder is not None:
            folder = folder.expanduser().resolve()
            if folder not in choices:
                choices.append(folder)
    default_note = (f" (press Enter for {DEFAULT_DESTINATION})" if claire_default
                    else " (press Enter is not a selection)")
    print(terminal_text(f"\n📁 Choose where this run will save files{default_note}:"))
    for i, folder in enumerate(choices, 1):
        badge = " ✨ create after you choose it" if not folder.exists() else ""
        if i == 1:
            label = "📍 current folder"
        elif folder == DEFAULT_DESTINATION:
            label = "🌈 Claire default"
        else:
            label = "📦 requested folder"
        print(terminal_text(f"  {i}. {label}: {folder}{badge}"))
    custom_number = len(choices) + 1
    print(terminal_text(f"  {custom_number}. ✏️  Enter another location"))
    print(terminal_text("  0. ❌ Cancel"))
    while True:
        try:
            answer = input_fn("Destination number or custom option: ").strip()
        except EOFError as exc:
            raise DownloadError("An interactive destination choice is required.") from exc
        if answer == "0":
            raise KeyboardInterrupt
        if not answer and claire_default:
            folder = DEFAULT_DESTINATION.expanduser().resolve()
            folder.mkdir(parents=True, exist_ok=True)
            print(terminal_text(f"✅ Saving this run to the Claire default: {folder}\n"))
            return folder
        if answer.casefold() in {"n", "new", "e", "custom"} or answer == str(custom_number):
            try:
                entered = input_fn("Enter the full destination path: ").strip().strip('"')
            except EOFError as exc:
                raise DownloadError("A custom destination path is required.") from exc
            if not entered:
                print(terminal_text("⚠️  A destination path is required."))
                continue
            folder = Path(os.path.expandvars(os.path.expanduser(entered))).resolve()
            if folder.exists() and not folder.is_dir():
                print(terminal_text(f"⚠️  That path is a file, not a folder: {folder}"))
                continue
            try:
                confirmed = input_fn(f"Use {folder}? Type YES to confirm: ").strip()
            except EOFError as exc:
                raise DownloadError("The custom destination was not confirmed.") from exc
            if confirmed.casefold() != "yes":
                print(terminal_text("↩️  Custom destination cancelled; choose again."))
                continue
            folder.mkdir(parents=True, exist_ok=True)
            if not folder.is_dir():
                raise DownloadError(f"Destination is not a directory: {folder}")
            print(terminal_text(f"✅ Saving this run to: {folder}\n"))
            return folder
        if answer.isdigit() and 1 <= int(answer) <= len(choices):
            folder = choices[int(answer) - 1]
            folder.mkdir(parents=True, exist_ok=True)
            if not folder.is_dir():
                raise DownloadError(f"Destination is not a directory: {folder}")
            print(terminal_text(f"✅ Saving this run to: {folder}\n"))
            return folder
        print(terminal_text("⚠️  Enter one of the displayed choices; Enter alone does not select a folder."))


@dataclass
class Clip:
    id: str
    studio_id: str
    url: str
    title: str
    raw: dict = field(default_factory=dict)

    @classmethod
    def from_raw(cls, raw: dict, base: str) -> Clip | None:
        link = raw.get("link") or raw.get("bannerLink") or raw.get("url")
        if not isinstance(link, str):
            return None
        url = urljoin(base, link)
        match = CLIP_PATH.search(urlsplit(url).path)
        if not match or not raw.get("title"):
            return None
        return cls(match[2], match[1], url, str(raw["title"]), raw)


def deduplicate(clips: list[Clip]) -> tuple[list[Clip], list[dict]]:
    groups: dict[tuple[str, str], list[Clip]] = {}
    for clip in clips:
        groups.setdefault((clip.studio_id, title_key(clip.title)), []).append(clip)
    chosen, duplicates = [], []
    for group in groups.values():
        ranked = sorted(group, key=lambda c: quality_score(c.raw), reverse=True)
        chosen.append(ranked[0])
        for discarded in ranked[1:]:
            duplicates.append({"kept": ranked[0].url, "skipped": discarded.url,
                               "title": clean_title(ranked[0].title),
                               "kept_quality": quality_score(ranked[0].raw),
                               "skipped_quality": quality_score(discarded.raw)})
    return chosen, duplicates


def dicts(value: Any):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from dicts(child)
    elif isinstance(value, list):
        for child in value:
            yield from dicts(child)


def hydration_from_html(source: str) -> dict:
    """Read the site's JSON assignment without executing arbitrary page JavaScript."""
    match = re.search(r"window\.__remixContext\s*=\s*", source)
    if not match:
        return {}
    try:
        return json.JSONDecoder().raw_decode(source[match.end():])[0]
    except (json.JSONDecodeError, TypeError):
        return {}


def listing_data(payload: dict, studio_id: str) -> dict:
    for obj in dicts(payload):
        if str(obj.get("studioId")) == studio_id and isinstance(obj.get("clips"), list):
            return obj
    return {}


def detail_data(payload: dict, clip_id: str) -> dict:
    for obj in dicts(payload):
        if str(obj.get("clipId", obj.get("id"))) == clip_id and obj.get("title"):
            return obj
    return {}


@dataclass(frozen=True)
class Media:
    url: str
    role: str
    alternate_urls: tuple[str, ...] = ()


@dataclass(frozen=True)
class ListingScope:
    key: str
    kind: str
    studio_id: str
    category_id: str | None = None
    category_slug: str = ""

    @property
    def description(self) -> str:
        if self.kind == "clip":
            return f"clip {self.category_id} from studio {self.studio_id}"
        if self.kind == "studio":
            return f"whole studio {self.studio_id}"
        name = self.category_slug.replace("-", " ").strip() or self.category_id or "unknown"
        return f"studio {self.studio_id} + category {name}"


def listing_scope(url: str) -> ListingScope:
    """Return a stable history identity for a studio, category, or one clip."""
    path = unquote(urlsplit(url).path)
    clip_match = CLIP_PATH.search(path)
    if clip_match:
        return ListingScope(f"clip:{clip_match[1]}:{clip_match[2]}", "clip",
                            clip_match[1], clip_match[2])
    studio_match = re.search(r"/(?:[a-z]{2}/)?studio/(\d+)(?:/|$)", path, re.I)
    if not studio_match:
        raise DownloadError(f"Could not identify a studio in listing URL: {url}")
    studio_id = studio_match[1]
    category_match = re.search(r"/Cat(\d+)(?:-([^/]+))?", path, re.I)
    if not category_match or category_match[1] == "0":
        return ListingScope(f"studio:{studio_id}", "studio", studio_id)
    category_id = category_match[1]
    return ListingScope(f"studio:{studio_id}:category:{category_id}", "studio-category",
                        studio_id, category_id, category_match[2] or "")


def fetlife_scope(url: str) -> ListingScope:
    """Match the durable scope key used by existing --later FetLife entries."""
    key = 'fetlife:' + hashlib.sha256(url.encode()).hexdigest()[:24]
    return ListingScope(key, 'studio', 'fetlife', None, '')


def twitter_scope(url: str) -> ListingScope:
    from modes import twitter
    key = twitter.identity(url)
    return ListingScope(key, 'studio', 'twitter', None, '')


def job_identity(row: dict) -> str:
    """Group trivial FetLife URL variants without changing legacy DB keys."""
    url = urlsplit(str(row.get('listing_url') or ''))
    if (url.hostname or '').casefold() in {'fetlife.com', 'www.fetlife.com'}:
        return 'fetlife-url:' + (unquote(url.path).rstrip('/') or '/').casefold()
    if (url.hostname or '').casefold() in {'x.com', 'www.x.com', 'twitter.com', 'www.twitter.com'}:
        from modes import twitter
        try:
            return twitter.identity(str(row.get('listing_url') or ''))
        except ValueError:
            pass
    return str(row.get('scope_key') or '')


def ask_rescan(scope: ListingScope, completed_at: str, studio: str = "", category: str = "",
               *, headless: bool = False, input_fn=input) -> bool:
    """Ask whether a completely downloaded cached scope should be checked for new clips."""
    completed_date = str(completed_at or "an earlier date")[:10]
    if scope.kind == "studio":
        subject = "This studio"
        detail = studio or f"Studio {scope.studio_id}"
    else:
        subject = "This studio/category"
        detail = " - ".join(part for part in (studio, category) if part) or scope.description
    message = (f"{subject} was completely downloaded as of {completed_date}.\n\n"
               f"{detail}\n\nDo you want to re-scan for new clips?")
    if os.name == "nt" and not headless:
        try:
            # A topmost Yes/No dialog remains visible when the terminal is
            # behind another window. No is the safe default button.
            flags = 0x00000004 | 0x00000020 | 0x00000100 | 0x00010000 | 0x00040000
            return ctypes.windll.user32.MessageBoxW(
                None, message, f"Clips4Sale downloader v{VERSION}", flags
            ) == 6  # IDYES
        except (AttributeError, OSError):
            pass
    if not getattr(sys.stdin, "isatty", lambda: False)() and input_fn is input:
        print(terminal_text(message + "\nUsing the saved scan in this non-interactive session."),
              file=sys.stderr, flush=True)
        return False
    print(terminal_text("\n" + message))
    print("  [1] Use the saved scan")
    print("  [2] Re-scan for new clips")
    try:
        return input_fn("Choose 1 or 2 [1]: ").strip() == "2"
    except EOFError:
        return False


def random_delay(low: float, high: float) -> float:
    """Return a two-decimal random delay, including the requested endpoints."""
    return round(random.uniform(low, high), 2)


class SharedPacingGate:
    """Reserve network-request slots across every process using the portable DB."""

    def __init__(self, database: Path, minimum: float, maximum: float):
        if minimum < 0 or maximum < minimum:
            raise ValueError("Shared pacing requires 0 <= minimum <= maximum")
        self.database = database
        self.minimum = float(minimum)
        self.maximum = float(maximum)

    def reserve(self) -> float:
        now = time.time()
        connection = sqlite3.connect(str(self.database), timeout=60, isolation_level=None)
        try:
            connection.execute("PRAGMA busy_timeout=60000")
            connection.execute(
                "CREATE TABLE IF NOT EXISTS shared_pacing ("
                "key TEXT PRIMARY KEY, reserved_at REAL NOT NULL, owner_pid INTEGER NOT NULL)"
            )
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT reserved_at FROM shared_pacing WHERE key='clips4sale-network'"
            ).fetchone()
            gap = random.uniform(self.minimum, self.maximum)
            reserved = max(now, (float(row[0]) if row else 0.0) + gap)
            connection.execute(
                "INSERT INTO shared_pacing(key, reserved_at, owner_pid) VALUES('clips4sale-network', ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET reserved_at=excluded.reserved_at, owner_pid=excluded.owner_pid",
                (reserved, os.getpid()),
            )
            connection.execute("COMMIT")
            return max(0.0, reserved - time.time())
        except BaseException:
            try:
                connection.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            connection.close()


class RunControls:
    """Console controls for pausing and choosing a job's next action."""

    def __init__(self, allow_restart: bool = True):
        self.allow_restart = allow_restart
        self.paused = threading.Event()
        self.stop_requested = threading.Event()
        self.restart_requested = threading.Event()
        self.finish_requested = threading.Event()
        self.skip_requested = threading.Event()
        self.stopped = threading.Event()
        self._suspended = 0
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None

    def start(self) -> bool:
        if os.name != "nt" or not getattr(sys.stdin, "isatty", lambda: False)():
            return False
        try:
            import msvcrt  # noqa: F401
        except ImportError:
            return False
        self._thread = threading.Thread(target=self._listen, name="c4sdl-hotkeys", daemon=True)
        self._thread.start()
        return True

    def _listen(self):
        import msvcrt
        while not self.stopped.is_set():
            with self._lock:
                suspended = self._suspended > 0
            if suspended:
                time.sleep(0.05)
                continue
            if not msvcrt.kbhit():
                time.sleep(0.05)
                continue
            key = msvcrt.getwch().casefold()
            if key in ('\x00', '\xe0'):
                key = '?' if msvcrt.getwch() == ';' else ''  # F1
            self._handle_key(key)

    def _confirm_restart(self) -> bool:
        message = ("Restart this Clips4Sale download job?\n\n"
                   "The current media transfer will finish first. Saved work will be recorded, "
                   "the controlled browser will close cleanly, and the same job will start again "
                   "with the same destination.")
        if os.name == "nt":
            try:
                flags = 0x00000004 | 0x00000020 | 0x00000100 | 0x00010000 | 0x00040000
                return ctypes.windll.user32.MessageBoxW(
                    None, message, f"Restart Clips4Sale downloader v{VERSION}?", flags
                ) == 6
            except (AttributeError, OSError):
                pass
        print(terminal_text(f"\n🔁 {message}"), flush=True)
        try:
            return input("Restart now? [y/N]: ").strip().casefold() in {"y", "yes"}
        except EOFError:
            return False

    def _handle_key(self, key: str):
        if key == 'v':
            print(terminal_text(f'\n🌈 Clips4Sale downloader v{VERSION}'), flush=True)
        elif key == '?':
            print(terminal_text('\n⌨️ P=pause/resume, V=version, Q=stop; paused: F=finished, N=next.'), flush=True)
        elif key == "p":
            if self.paused.is_set():
                self.paused.clear()
            else:
                self.paused.set()
        elif key == "q":
            self.stop_requested.set()
        elif key == 'f' and self.paused.is_set():
            self.finish_requested.set()
            self.stop_requested.set()
            self.paused.clear()
        elif key == 'n' and self.paused.is_set():
            self.skip_requested.set()
            self.stop_requested.set()
            self.paused.clear()
        elif (self.allow_restart and key in ("\x12", "\x15")
              and not self.restart_requested.is_set()):  # Ctrl+R / Ctrl+U
            if self._confirm_restart():
                self.restart_requested.set()
                self.stop_requested.set()
                self.paused.clear()

    @contextmanager
    def suspend_input(self):
        with self._lock:
            self._suspended += 1
        try:
            yield
        finally:
            with self._lock:
                self._suspended = max(0, self._suspended - 1)

    def checkpoint(self, panel, label: str = "next safe checkpoint") -> bool:
        announced = False
        restart_hint = ', Ctrl+R=restart' if self.allow_restart else ''
        while self.paused.is_set() and not self.stop_requested.is_set():
            if not announced:
                panel.log(f"⏸️ Paused at {label}. P=resume, F=mark caught up, N=next job, Q=stop{restart_hint}.")
                announced = True
            if hasattr(panel, "draw_status"):
                panel.draw_status("⏸️ Paused — P resume | F finished | N next | Q stop" +
                                  (" | Ctrl+R restart" if self.allow_restart else ""))
            time.sleep(0.1)
        if announced and not self.stop_requested.is_set():
            panel.log("▶️ Resumed.")
        return not self.stop_requested.is_set()

    def close(self):
        self.stopped.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=0.3)


class DownloadPacer:
    """Share non-repeating scheduled delays across one job's browser/downloads."""

    def __init__(self, panel: ProgressPanel, pump=None, shared_gate: SharedPacingGate | None = None):
        self.panel = panel
        self.pump = pump
        self.shared_gate = shared_gate
        self.video_downloads = 0
        self.next_long_pause = random.randint(17, 27)
        self.last_wait_ticks: int | None = None

    def choose_wait(self, seconds: float, bounds: tuple[float, float] | None = None) -> float:
        """Exclude the last positive wait at hundredth-of-a-second precision.

        Bounded pauses stay within their requested range. Fixed/minimum waits
        round upward and, only on a collision, gain 0.01–1.00s. A zero wait
        remains a no-op and does not erase the previous actual wait.
        """
        if seconds <= 0:
            return 0.0
        ticks = math.ceil(round(seconds * 100, 8))
        if bounds is not None:
            low = math.ceil(round(bounds[0] * 100, 8))
            high = math.floor(round(bounds[1] * 100, 8))
            if low <= 0 or high < low or not low <= ticks <= high:
                raise ValueError("Wait must fit its positive hundredth-second range")
        if ticks == self.last_wait_ticks:
            if bounds is None:
                ticks += random.randint(1, 100)
            else:
                if high == low:
                    raise ValueError("Wait range has no alternative to the previous delay")
                # Select from the remaining ticks directly: repeated RNG
                # results cannot cause an unbounded re-roll loop.
                ticks = low + random.randrange(high - low)
                if ticks >= self.last_wait_ticks:
                    ticks += 1
        self.last_wait_ticks = ticks
        return ticks / 100

    def pause(self, seconds: float, bounds: tuple[float, float] | None = None, on_scheduled=None):
        seconds = self.choose_wait(seconds, bounds)
        if on_scheduled is not None:
            on_scheduled(seconds)
        if seconds <= 0:
            return seconds
        self.panel.wait(seconds, self.pump)
        return seconds

    def browser_pause(self, page, seconds: float):
        seconds = self.choose_wait(seconds)
        if seconds > 0:
            # Keep the same visible countdown used for download pacing.  A
            # silent Playwright wait made the console look hung between clip
            # pages and also prevented the user from seeing the remaining time.
            self.panel.wait(seconds, self.pump)
        return seconds

    def shared_turn(self, label: str) -> float:
        if self.shared_gate is None:
            return 0.0
        seconds = self.shared_gate.reserve()
        if seconds > 0:
            self.panel.log(f"🌐 Shared pacing: {seconds:.2f}s before {label}.")
            self.panel.wait(seconds, self.pump)
        return seconds

    def video_downloaded(self):
        self.video_downloads += 1
        # Every video gets its own small, two-decimal pause.
        self.pause(random_delay(*VIDEO_PAUSE_RANGE), VIDEO_PAUSE_RANGE)
        # The five-video pause is independent; if both milestones coincide,
        # both requested pauses are honored in sequence.
        if self.video_downloads % 5 == 0:
            self.pause(random_delay(*FIVE_VIDEO_PAUSE_RANGE), FIVE_VIDEO_PAUSE_RANGE)
        if self.video_downloads >= self.next_long_pause:
            self.pause(random_delay(*LONG_VIDEO_PAUSE_RANGE), LONG_VIDEO_PAUSE_RANGE)
            self.next_long_pause = self.video_downloads + random.randint(17, 27)


class DownloadDatabase:
    """Small WAL-backed job ledger shared by runs using one destination.

    The clip id is the durable identity.  That is intentional: the same clip
    can be returned by two category listings, but it must still have one set of
    files in the destination.  Media rows additionally remember the source
    URL, so a completed item can be skipped without re-downloading it.
    """

    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(str(path), timeout=60, isolation_level=None)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA busy_timeout=60000")
        for attempt in range(10):
            try:
                self.connection.execute("PRAGMA journal_mode=WAL")
                break
            except sqlite3.OperationalError as exc:
                if "locked" not in str(exc).casefold() or attempt == 9:
                    raise
                time.sleep(0.05 * (attempt + 1))
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS clips (
                studio_id TEXT NOT NULL,
                clip_id TEXT NOT NULL,
                title TEXT NOT NULL,
                url TEXT NOT NULL,
                category TEXT,
                filename_base TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                updated_at TEXT NOT NULL,
                PRIMARY KEY (studio_id, clip_id)
            );
            CREATE TABLE IF NOT EXISTS media (
                studio_id TEXT NOT NULL,
                clip_id TEXT NOT NULL,
                role TEXT NOT NULL,
                url TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                path TEXT,
                bytes INTEGER,
                duration REAL,
                width INTEGER,
                height INTEGER,
                attempts INTEGER NOT NULL DEFAULT 0,
                owner_pid INTEGER,
                error TEXT,
                sha256 TEXT,
                content_hash TEXT,
                verified_at TEXT,
                mtime_ns INTEGER,
                visual_hashes TEXT,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (studio_id, clip_id, role, url),
                FOREIGN KEY (studio_id, clip_id)
                    REFERENCES clips(studio_id, clip_id)
            );
            CREATE INDEX IF NOT EXISTS media_status_idx
                ON media(studio_id, clip_id, status);
            CREATE INDEX IF NOT EXISTS media_url_role_idx
                ON media(role, url, status);
            CREATE TABLE IF NOT EXISTS discovery_cache (
                listing_url TEXT PRIMARY KEY,
                studio_id TEXT NOT NULL,
                studio TEXT NOT NULL,
                category TEXT,
                clips_json TEXT NOT NULL,
                discovered INTEGER NOT NULL,
                completed_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS run_history (
                run_id TEXT PRIMARY KEY,
                scope_key TEXT NOT NULL,
                scope_kind TEXT NOT NULL,
                studio_id TEXT NOT NULL,
                category_id TEXT,
                listing_url TEXT NOT NULL,
                studio TEXT,
                category TEXT,
                destination TEXT NOT NULL,
                status TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                discovered INTEGER,
                selected INTEGER,
                files INTEGER,
                errors INTEGER,
                owner_pid INTEGER
            );
            CREATE INDEX IF NOT EXISTS run_history_scope_idx
                ON run_history(scope_key, started_at DESC);
            CREATE TABLE IF NOT EXISTS category_preferences (
                category TEXT PRIMARY KEY,
                keep_count INTEGER NOT NULL DEFAULT 0,
                discard_count INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS duplicate_decisions (
                content_hash TEXT PRIMARY KEY,
                preferred_category TEXT,
                preferred_path TEXT,
                decided_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS shared_pacing (
                key TEXT PRIMARY KEY,
                reserved_at REAL NOT NULL,
                owner_pid INTEGER NOT NULL
            );
            """
        )
        # Existing portable/AppData ledgers are upgraded in place. SQLite's
        # ALTER TABLE retains all earlier rows and keeps migration idempotent.
        existing_columns = {row[1] for row in self.connection.execute("PRAGMA table_info(media)")}
        for name, declaration in {
            "sha256": "TEXT", "content_hash": "TEXT", "verified_at": "TEXT",
            "mtime_ns": "INTEGER", "visual_hashes": "TEXT",
        }.items():
            if name not in existing_columns:
                self.connection.execute(f"ALTER TABLE media ADD COLUMN {name} {declaration}")
        run_columns = {row[1] for row in self.connection.execute("PRAGMA table_info(run_history)")}
        if "owner_pid" not in run_columns:
            self.connection.execute("ALTER TABLE run_history ADD COLUMN owner_pid INTEGER")
        self.connection.execute(
            "CREATE INDEX IF NOT EXISTS media_content_hash_idx ON media(content_hash, status)"
        )

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")

    @staticmethod
    def _pid_alive(pid: int | None) -> bool:
        if not pid or pid <= 0:
            return False
        if os.name == "nt":
            # os.kill(pid, 0) is NOT a liveness check on Windows: zero is
            # CTRL_C_EVENT and can interrupt this process and its browser
            # driver. Query a process handle without sending any signal.
            from ctypes import wintypes
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
            kernel.OpenProcess.restype = wintypes.HANDLE
            kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
            kernel.WaitForSingleObject.restype = wintypes.DWORD
            kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
            kernel.CloseHandle.restype = wintypes.BOOL
            handle = kernel.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE only
            if not handle:
                # Only a missing PID proves the owner is gone. Access denied
                # or an unexpected query error must not steal a live claim.
                return ctypes.get_last_error() != 87  # ERROR_INVALID_PARAMETER
            try:
                return kernel.WaitForSingleObject(handle, 0) != 0  # WAIT_OBJECT_0 = exited
            finally:
                kernel.CloseHandle(handle)
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except OSError:
            # PermissionError still means a process may own the download.
            return True
        return True

    def set_metadata(self, **values: Any):
        for key, value in values.items():
            self.connection.execute(
                "INSERT INTO metadata(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, json.dumps(value, ensure_ascii=False)),
            )

    def metadata(self, key: str) -> Any:
        row = self.connection.execute("SELECT value FROM metadata WHERE key=?", (key,)).fetchone()
        if not row:
            return None
        try:
            return json.loads(row["value"])
        except json.JSONDecodeError:
            return row["value"]

    def previous_scope_activity(self, scope: ListingScope) -> dict | None:
        """Find the latest run, or an older listing cache from before run history existed."""
        row = self.connection.execute(
            "SELECT * FROM run_history WHERE scope_key=? ORDER BY started_at DESC, rowid DESC LIMIT 1",
            (scope.key,),
        ).fetchone()
        if row:
            return dict(row)
        # Version 0.6 cached listings but did not append run records. Recover
        # that evidence so the first 0.7 run still gives a useful reminder.
        rows = self.connection.execute(
            "SELECT * FROM discovery_cache WHERE studio_id=? ORDER BY completed_at DESC",
            (scope.studio_id,),
        ).fetchall()
        for cached in rows:
            try:
                cached_scope = listing_scope(cached["listing_url"])
            except DownloadError:
                continue
            if cached_scope.key == scope.key:
                return {
                    "scope_key": scope.key,
                    "scope_kind": scope.kind,
                    "studio_id": scope.studio_id,
                    "category_id": scope.category_id,
                    "listing_url": cached["listing_url"],
                    "studio": cached["studio"],
                    "category": cached["category"],
                    "destination": None,
                    "status": "listing-cached",
                    "started_at": cached["completed_at"],
                    "finished_at": cached["completed_at"],
                    "discovered": cached["discovered"],
                    "selected": None,
                    "files": None,
                    "errors": None,
                }
        return None

    def completed_scope_activity(self, scope: ListingScope) -> dict | None:
        """Return the latest error-free completed run for the requested scope."""
        row = self.connection.execute(
            "SELECT * FROM run_history WHERE scope_key=? AND status='complete' "
            "ORDER BY finished_at DESC, rowid DESC LIMIT 1",
            (scope.key,),
        ).fetchone()
        return dict(row) if row else None

    def completed_fetlife_activity(self, url: str) -> dict | None:
        """Find a caught-up profile despite www, case, or trailing-slash changes."""
        identity = job_identity({'listing_url': url})
        rows = self.connection.execute(
            "SELECT * FROM run_history WHERE studio_id='fetlife' AND status='complete' "
            "ORDER BY finished_at DESC, rowid DESC"
        )
        return next((dict(row) for row in rows if job_identity(dict(row)) == identity), None)

    def completed_twitter_activity(self, url: str) -> dict | None:
        identity = job_identity({'listing_url': url})
        rows = self.connection.execute(
            "SELECT * FROM run_history WHERE studio_id='twitter' AND status='complete' "
            "ORDER BY finished_at DESC, rowid DESC"
        )
        return next((dict(row) for row in rows if job_identity(dict(row)) == identity), None)

    def resumable_runs(self, limit: int | None = None) -> list[dict]:
        """Return the latest state of each scope, omitting completed jobs."""
        query = """SELECT * FROM run_history
                   ORDER BY started_at DESC, rowid DESC"""
        rows = self.connection.execute(query).fetchall()
        result = []
        seen_scopes = set()
        active_scopes = active_run_scopes()
        for row in rows:
            item = dict(row)
            identity = job_identity(item)
            if identity in seen_scopes:
                continue
            seen_scopes.add(identity)
            if item.get('status') in {'complete', 'planned', 'planned-with-errors', 'superseded', 'pruned'}:
                continue
            if item.get("status") == "running":
                if item.get("scope_key") in active_scopes or self._pid_alive(item.get("owner_pid")):
                    item["status"] = "running"
                else:
                    # A reboot, old schema, or a process that exited before its
                    # final ledger update leaves a stale 'running' row.
                    item["status"] = "interrupted"
            if item['status'] not in {'running', 'queued-for-later'} and job_is_reserved(item['scope_key']):
                item['status'] = 'queued'
            result.append(item)
            if limit is not None and len(result) >= limit:
                break
        return result

    def supersede_prior_runs(self, scope: ListingScope, keep_run_id: str):
        """Hide older non-live attempts for a scope after a newer resume starts."""
        rows = self.connection.execute(
            "SELECT run_id, status, owner_pid FROM run_history "
            "WHERE scope_key=? AND run_id<>? AND status NOT IN "
            "('complete', 'planned', 'planned-with-errors', 'superseded')",
            (scope.key, keep_run_id),
        ).fetchall()
        for row in rows:
            if row["status"] == "running" and self._pid_alive(row["owner_pid"]):
                continue
            self.connection.execute(
                "UPDATE run_history SET status='superseded', finished_at=?, owner_pid=NULL WHERE run_id=?",
                (self._now(), row["run_id"]),
            )

    def successful_still_media(self) -> list[dict]:
        """Return saved still-image rows used to identify obsolete variants."""
        rows = self.connection.execute(
            """SELECT studio_id, clip_id, role, url, path, bytes, width, height,
                      updated_at, mtime_ns, visual_hashes
               FROM media
               WHERE status='success' AND path IS NOT NULL
                 AND (role='thumbnail' OR role='image' OR role LIKE 'image-%')
               ORDER BY studio_id, clip_id, updated_at"""
        ).fetchall()
        return [dict(row) for row in rows]

    def successful_still_media_for_clip(self, studio_id: str, clip_id: str) -> list[dict]:
        rows = self.connection.execute(
            """SELECT studio_id, clip_id, role, url, path, bytes, width, height,
                      updated_at, mtime_ns, visual_hashes
               FROM media WHERE status='success' AND path IS NOT NULL
                 AND studio_id=? AND clip_id=?
                 AND (role='thumbnail' OR role='image' OR role LIKE 'image-%')
               ORDER BY updated_at""", (studio_id, clip_id)
        ).fetchall()
        return [dict(row) for row in rows]

    def mark_media_recycled(self, row: dict):
        """Record a user-approved Recycle Bin cleanup without erasing history."""
        self.connection.execute(
            """UPDATE media SET status='recycled-old-variant', owner_pid=NULL,
                      error='Recycled after higher-quality same-image variant was retained',
                      updated_at=?
               WHERE studio_id=? AND clip_id=? AND role=? AND url=?""",
            (self._now(), row["studio_id"], row["clip_id"], row["role"], row["url"]),
        )

    def start_scope_run(self, scope: ListingScope, listing_url: str, destination: Path) -> str:
        """Append a run record; prior history is never overwritten."""
        run_id = uuid.uuid4().hex
        self.connection.execute(
            """INSERT INTO run_history(
                   run_id, scope_key, scope_kind, studio_id, category_id,
                   listing_url, destination, status, started_at, owner_pid
               ) VALUES(?, ?, ?, ?, ?, ?, ?, 'running', ?, ?)""",
            (run_id, scope.key, scope.kind, scope.studio_id, scope.category_id,
             listing_url, str(destination), self._now(), os.getpid()),
        )
        return run_id

    def enqueue_scope_run(self, scope: ListingScope, listing_url: str, destination: Path) -> str:
        """Add a durable 100%-error placeholder that remains until run later."""
        run_id = uuid.uuid4().hex
        self.connection.execute(
            """INSERT INTO run_history(
                   run_id, scope_key, scope_kind, studio_id, category_id,
                   listing_url, destination, status, started_at, selected, errors
               ) VALUES(?, ?, ?, ?, ?, ?, ?, 'queued-for-later', ?, 1, 1)""",
            (run_id, scope.key, scope.kind, scope.studio_id, scope.category_id,
             listing_url, str(destination), self._now()),
        )
        return run_id

    def finish_scope_run(self, run_id: str, report: dict):
        """Complete the current append-only history row with its final summary."""
        clips = report.get("clips") or []
        files = sum(len(item.get("files") or []) for item in clips)
        errors = (int(report['error_count']) if report.get('error_count') is not None else
                  sum(len(item.get("errors") or []) for item in clips) + len(report.get("errors") or []))
        if report.get("dry_run") and report.get("completed"):
            status = "planned-with-errors" if errors else "planned"
        elif report.get('manual_caught_up'):
            status = 'complete'
        elif report.get("restart_requested"):
            status = "restarting"
        elif report.get("safe_stop_requested"):
            status = "paused"
        elif report.get("completed"):
            status = "complete-with-errors" if errors else "complete"
        else:
            status = "interrupted" if any("Interrupt" in str(error) for error in report.get("errors") or []) else "failed"
        self.connection.execute(
            """UPDATE run_history SET status=?, finished_at=?, studio=?, category=?,
                   discovered=?, selected=?, files=?, errors=?, owner_pid=NULL WHERE run_id=?""",
            (status, self._now(), report.get("studio"), report.get("category"),
             report.get("discovered"), report.get("selected"), files, errors, run_id),
        )

    def merge_legacy(self, source: Path):
        """Import an older destination ledger into the private shared ledger."""
        source = source.expanduser().resolve()
        if source == self.path.resolve() or not source.is_file():
            return 0
        try:
            stat = source.stat()
            signature = f"{stat.st_size}:{stat.st_mtime_ns}"
        except OSError:
            return 0
        marker_key = f"legacy-import::{source}"
        marker = self.metadata(marker_key)
        if marker == signature:
            return 0
        uri = source.as_uri() + "?mode=ro"
        imported = 0
        legacy = sqlite3.connect(uri, uri=True, timeout=5)
        legacy.row_factory = sqlite3.Row
        try:
            tables = {row[0] for row in legacy.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if "metadata" in tables:
                for row in legacy.execute("SELECT key, value FROM metadata"):
                    self.connection.execute("INSERT OR IGNORE INTO metadata(key, value) VALUES(?, ?)",
                                            (row["key"], row["value"]))
                    imported += 1
            if "discovery_cache" in tables:
                columns = ("listing_url", "studio_id", "studio", "category", "clips_json",
                           "discovered", "completed_at")
                for row in legacy.execute(f"SELECT {', '.join(columns)} FROM discovery_cache"):
                    self.connection.execute(
                        f"INSERT OR IGNORE INTO discovery_cache({', '.join(columns)}) VALUES({', '.join('?' for _ in columns)})",
                        tuple(row[column] for column in columns))
                    imported += 1
            if "run_history" in tables:
                columns = ("run_id", "scope_key", "scope_kind", "studio_id", "category_id",
                           "listing_url", "studio", "category", "destination", "status",
                           "started_at", "finished_at", "discovered", "selected", "files", "errors")
                for row in legacy.execute(f"SELECT {', '.join(columns)} FROM run_history"):
                    self.connection.execute(
                        f"INSERT OR IGNORE INTO run_history({', '.join(columns)}) VALUES({', '.join('?' for _ in columns)})",
                        tuple(row[column] for column in columns))
                    imported += 1
            if "clips" in tables:
                columns = ("studio_id", "clip_id", "title", "url", "category", "filename_base",
                           "status", "updated_at")
                for row in legacy.execute(f"SELECT {', '.join(columns)} FROM clips"):
                    values = tuple(row[column] for column in columns)
                    self.connection.execute(
                        f"INSERT OR IGNORE INTO clips({', '.join(columns)}) VALUES({', '.join('?' for _ in columns)})",
                        values)
                    if row["status"] == "complete":
                        self.connection.execute(
                            "UPDATE clips SET status='complete', updated_at=? "
                            "WHERE studio_id=? AND clip_id=? AND status!='complete'",
                            (row["updated_at"], row["studio_id"], row["clip_id"]))
                    imported += 1
            if "media" in tables:
                source_columns = {row[1] for row in legacy.execute("PRAGMA table_info(media)")}
                columns = tuple(column for column in (
                    "studio_id", "clip_id", "role", "url", "status", "path", "bytes",
                    "duration", "width", "height", "attempts", "owner_pid", "error",
                    "sha256", "content_hash", "verified_at", "mtime_ns", "visual_hashes", "updated_at"
                ) if column in source_columns)
                for row in legacy.execute(f"SELECT {', '.join(columns)} FROM media"):
                    values = tuple(row[column] for column in columns)
                    self.connection.execute(
                        f"INSERT OR IGNORE INTO media({', '.join(columns)}) VALUES({', '.join('?' for _ in columns)})",
                        values)
                    if row["status"] == "success":
                        optional = {key: row[key] for key in
                                    ("sha256", "content_hash", "verified_at", "mtime_ns", "visual_hashes")
                                    if key in source_columns}
                        self.connection.execute(
                            """UPDATE media SET status='success', path=?, bytes=?, duration=?, width=?, height=?,
                               attempts=?, owner_pid=NULL, error=NULL, sha256=COALESCE(?, sha256),
                               content_hash=COALESCE(?, content_hash), verified_at=COALESCE(?, verified_at),
                               mtime_ns=COALESCE(?, mtime_ns), visual_hashes=COALESCE(?, visual_hashes), updated_at=?
                               WHERE studio_id=? AND clip_id=? AND role=? AND url=? AND status!='success'""",
                            (row["path"], row["bytes"], row["duration"], row["width"], row["height"],
                             row["attempts"], optional.get("sha256"), optional.get("content_hash"),
                             optional.get("verified_at"), optional.get("mtime_ns"), optional.get("visual_hashes"),
                             row["updated_at"], row["studio_id"], row["clip_id"],
                             row["role"], row["url"]))
                    imported += 1
            if "category_preferences" in tables:
                for row in legacy.execute("SELECT category, keep_count, discard_count, updated_at FROM category_preferences"):
                    self.connection.execute(
                        """INSERT INTO category_preferences(category, keep_count, discard_count, updated_at)
                           VALUES(?, ?, ?, ?) ON CONFLICT(category) DO UPDATE SET
                           keep_count=category_preferences.keep_count + excluded.keep_count,
                           discard_count=category_preferences.discard_count + excluded.discard_count,
                           updated_at=MAX(category_preferences.updated_at, excluded.updated_at)""",
                        tuple(row),
                    )
                    imported += 1
        finally:
            legacy.close()
        # A destination-local database can be very large.  Remember the exact
        # source revision after a successful import so subsequent starts do
        # not scan and merge the same rows again.
        self.connection.execute(
            "INSERT INTO metadata(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (marker_key, json.dumps(signature)),
        )
        return imported

    def store_discovery(self, listing_url: str, clips: list[Clip], studio: str, category: str,
                        scroll_steps: int | None = None):
        """Persist a stable listing and the depth needed to reach its boundary."""
        self.connection.execute(
            """INSERT INTO discovery_cache(listing_url, studio_id, studio, category,
                                             clips_json, discovered, completed_at)
               VALUES(?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(listing_url) DO UPDATE SET
                   studio_id=excluded.studio_id, studio=excluded.studio,
                   category=excluded.category, clips_json=excluded.clips_json,
                   discovered=excluded.discovered, completed_at=excluded.completed_at""",
            (listing_url, clips[0].studio_id if clips else "", studio, category or None,
             json.dumps([clip.raw for clip in clips], ensure_ascii=False), len(clips), self._now()),
        )
        if scroll_steps is not None:
            self.set_metadata(**{f"discovery-scroll-steps::{listing_url}": int(scroll_steps)})

    def discovery_cache_info(self, listing_url: str) -> dict | None:
        row = self.connection.execute(
            "SELECT studio_id, studio, category, discovered, completed_at "
            "FROM discovery_cache WHERE listing_url=?",
            (listing_url,),
        ).fetchone()
        if not row:
            return None
        info = dict(row)
        info["scroll_steps"] = self.metadata(f"discovery-scroll-steps::{listing_url}")
        return info

    def cached_discovery(self, listing_url: str) -> tuple[list[Clip], str, str] | None:
        row = self.connection.execute(
            "SELECT studio, category, clips_json FROM discovery_cache WHERE listing_url=?",
            (listing_url,),
        ).fetchone()
        if not row:
            return None
        try:
            raws = json.loads(row["clips_json"])
            clips = [clip for raw in raws if (clip := Clip.from_raw(raw, listing_url))]
        except (TypeError, json.JSONDecodeError):
            return None
        if not clips:
            return None
        return clips, str(row["studio"] or ""), str(row["category"] or "")

    def completed_media(self, clip: Clip) -> list[dict]:
        """Return a complete clip's saved rows, or empty if any file is absent."""
        clip_row = self.connection.execute(
            "SELECT status FROM clips WHERE studio_id=? AND clip_id=?",
            (clip.studio_id, clip.id),
        ).fetchone()
        if not clip_row or clip_row["status"] != "complete":
            return []
        rows = self.connection.execute(
            "SELECT * FROM media WHERE studio_id=? AND clip_id=? AND status='success' "
            "ORDER BY role, updated_at", (clip.studio_id, clip.id),
        ).fetchall()
        saved = []
        for row in rows:
            if not row["path"] or not Path(row["path"]).is_file():
                return []
            item = {"path": row["path"], "role": row["role"], "bytes": row["bytes"]}
            for key in ("duration", "width", "height", "sha256", "content_hash",
                        "verified_at", "mtime_ns", "visual_hashes"):
                if row[key] is not None:
                    item[key] = row[key]
            saved.append(item)
        return saved

    def _verify_row(self, row: sqlite3.Row | dict, ffprobe: str, ffmpeg: str) -> dict | None:
        """Verify bytes and decodability, then persist portable hashes/manifest data."""
        path = Path(str(row["path"] or ""))
        try:
            info = verify_saved_file(path, str(row["role"] or ""), ffprobe, ffmpeg)
        except Exception as exc:
            self.connection.execute(
                """UPDATE media SET status='failed', owner_pid=NULL, error=?, updated_at=?
                   WHERE studio_id=? AND clip_id=? AND role=? AND url=?""",
                (f"Verification failed: {exc}", self._now(), row["studio_id"], row["clip_id"],
                 row["role"], row["url"]),
            )
            self.connection.execute(
                "UPDATE clips SET status='failed', updated_at=? WHERE studio_id=? AND clip_id=?",
                (self._now(), row["studio_id"], row["clip_id"]),
            )
            return None
        self.connection.execute(
            """UPDATE media SET status='success', path=?, bytes=?, duration=?, width=?, height=?,
                       sha256=?, content_hash=?, verified_at=?, mtime_ns=?, visual_hashes=?,
                       owner_pid=NULL, error=NULL, updated_at=?
               WHERE studio_id=? AND clip_id=? AND role=? AND url=?""",
            (str(path), info.get("bytes"), info.get("duration"), info.get("width"),
             info.get("height"), info.get("sha256"), info.get("content_hash"),
             info.get("verified_at"), info.get("mtime_ns"), info.get("visual_hashes_json"),
             self._now(), row["studio_id"], row["clip_id"], row["role"], row["url"]),
        )
        return {"path": str(path), "role": row["role"], **{
            key: value for key, value in info.items() if key != "visual_hashes_json" and value is not None
        }}

    def verified_completed_media(self, clip: Clip, ffprobe: str, ffmpeg: str) -> list[dict]:
        """Return a complete clip only after every saved file passes verification."""
        clip_row = self.connection.execute(
            "SELECT status FROM clips WHERE studio_id=? AND clip_id=?",
            (clip.studio_id, clip.id),
        ).fetchone()
        if not clip_row or clip_row["status"] != "complete":
            return []
        rows = self.connection.execute(
            "SELECT * FROM media WHERE studio_id=? AND clip_id=? AND status='success' "
            "ORDER BY role, updated_at", (clip.studio_id, clip.id),
        ).fetchall()
        verified = []
        for row in rows:
            saved = self._verify_row(row, ffprobe, ffmpeg)
            if not saved:
                return []
            verified.append(saved)
        return verified

    def upsert_clip(self, clip: Clip, category: str = "", filename_base: str = ""):
        now = self._now()
        self.connection.execute(
            """INSERT INTO clips(studio_id, clip_id, title, url, category, filename_base, status, updated_at)
               VALUES(?, ?, ?, ?, ?, ?, 'pending', ?)
               ON CONFLICT(studio_id, clip_id) DO UPDATE SET
                   title=excluded.title, url=excluded.url,
                   category=COALESCE(excluded.category, clips.category),
                   filename_base=COALESCE(excluded.filename_base, clips.filename_base),
                   updated_at=excluded.updated_at""",
            (clip.studio_id, clip.id, clip.title, clip.url, category or None,
             filename_base or None, now),
        )

    def claim_media(self, clip: Clip, media: Media, expected_path: Path) -> bool:
        """Atomically reserve a media item for this process.

        A second concurrent downloader sees ``processing`` and skips the item.
        The same URL is also shared across duplicate clip records, so a media
        file cannot be downloaded twice merely because the site exposed it
        under two clip identities. A crashed process can be reclaimed because
        its PID is no longer alive.
        """
        now = self._now()
        with self.connection:
            # Serialize the read-and-claim decision across processes. Without
            # an immediate write transaction, two runs could both observe a
            # missing URL owner before either inserts its processing row.
            self.connection.execute("BEGIN IMMEDIATE")
            rows = self.connection.execute(
                "SELECT * FROM media "
                "WHERE (studio_id=? AND clip_id=? AND role=?) OR url=? "
                "ORDER BY CASE status WHEN 'success' THEN 0 WHEN 'processing' THEN 1 ELSE 2 END, updated_at DESC",
                (clip.studio_id, clip.id, media.role, media.url),
            ).fetchall()

            def link_success(row):
                # Store an alias row for this clip so finish_clip() and future
                # resume runs can resolve the shared file through this clip's
                # own URL key without downloading it again.
                self.connection.execute(
                    """INSERT INTO media(studio_id, clip_id, role, url, status, path,
                                          bytes, duration, width, height, attempts,
                                          owner_pid, error, updated_at)
                       VALUES(?, ?, ?, ?, 'success', ?, ?, ?, ?, ?, ?, NULL, NULL, ?)
                       ON CONFLICT(studio_id, clip_id, role, url) DO UPDATE SET
                           status='success', path=excluded.path, bytes=excluded.bytes,
                           duration=excluded.duration, width=excluded.width,
                           height=excluded.height, owner_pid=NULL, error=NULL,
                           updated_at=excluded.updated_at""",
                    (clip.studio_id, clip.id, media.role, media.url, row["path"],
                     row["bytes"], row["duration"], row["width"], row["height"],
                     row["attempts"] or 0, now),
                )

            for row in rows:
                if row["status"] == "success" and row["path"]:
                    try:
                        valid = Path(row["path"]).is_file()
                    except OSError:
                        valid = False
                    if valid:
                        if (row["studio_id"], row["clip_id"], row["role"], row["url"]) != (
                                clip.studio_id, clip.id, media.role, media.url):
                            link_success(row)
                        return False
                if row["status"] == "processing" and self._pid_alive(row["owner_pid"]):
                    return False

            # A file from an earlier run may predate the database, or the
            # process may have published it just before its DB transaction.
            # Adopt that exact deterministic path instead of creating a
            # collision-suffixed duplicate.
            existing = expected_path if expected_path.is_file() else None
            if existing is None and expected_path.suffix == ".media":
                candidates = [path for path in expected_path.parent.glob(expected_path.stem + ".*")
                              if path.suffix not in {".media", ".part"} and path.is_file()]
                existing = candidates[0] if len(candidates) == 1 else None
            if existing is not None:
                self.connection.execute(
                    """INSERT INTO media(studio_id, clip_id, role, url, status, path,
                                          bytes, attempts, owner_pid, error, updated_at)
                       VALUES(?, ?, ?, ?, 'success', ?, ?, 0, NULL, NULL, ?)
                       ON CONFLICT(studio_id, clip_id, role, url) DO UPDATE SET
                           status='success', path=excluded.path, bytes=excluded.bytes,
                           owner_pid=NULL, error=NULL, updated_at=excluded.updated_at""",
                    (clip.studio_id, clip.id, media.role, media.url, str(existing),
                     existing.stat().st_size, now),
                )
                return False

            self.connection.execute(
                """INSERT INTO media(studio_id, clip_id, role, url, status, path, attempts,
                                      owner_pid, error, updated_at)
                   VALUES(?, ?, ?, ?, 'processing', ?, 1, ?, NULL, ?)
                   ON CONFLICT(studio_id, clip_id, role, url) DO UPDATE SET
                       status='processing', path=NULL, owner_pid=excluded.owner_pid,
                       attempts=media.attempts + 1, error=NULL, updated_at=excluded.updated_at""",
                (clip.studio_id, clip.id, media.role, media.url, str(expected_path), os.getpid(), now),
            )
        return True

    def record_success(self, clip: Clip, media: Media, saved: dict):
        self.connection.execute(
            """UPDATE media SET status='success', path=?, bytes=?, duration=?, width=?, height=?,
                               sha256=?, content_hash=?, verified_at=?, mtime_ns=?, visual_hashes=?,
                               owner_pid=NULL, error=NULL, updated_at=?
               WHERE studio_id=? AND clip_id=? AND role=? AND url=?""",
            (saved["path"], saved.get("bytes"), saved.get("duration"), saved.get("width"),
             saved.get("height"), saved.get("sha256"), saved.get("content_hash"),
             saved.get("verified_at"), saved.get("mtime_ns"), saved.get("visual_hashes_json"),
             self._now(), clip.studio_id, clip.id, media.role, media.url),
        )

    def verified_successful_media(self, clip: Clip, media: Media, ffprobe: str, ffmpeg: str) -> dict | None:
        row = self.connection.execute(
            "SELECT * FROM media WHERE studio_id=? AND clip_id=? AND role=? AND url=?",
            (clip.studio_id, clip.id, media.role, media.url),
        ).fetchone()
        if not row or row["status"] != "success" or not row["path"]:
            return None
        return self._verify_row(row, ffprobe, ffmpeg)

    def duplicate_candidates(self, content_hash: str) -> list[dict]:
        rows = self.connection.execute(
            """SELECT m.*, c.category FROM media m
               LEFT JOIN clips c ON c.studio_id=m.studio_id AND c.clip_id=m.clip_id
               WHERE m.status='success' AND m.content_hash=? AND m.path IS NOT NULL
               ORDER BY m.updated_at""", (content_hash,),
        ).fetchall()
        unique: dict[str, dict] = {}
        for row in rows:
            candidate = dict(row)
            path = Path(str(candidate.get("path") or ""))
            if not path.is_file():
                continue
            key = str(path.resolve()).casefold()
            if key not in unique:
                unique[key] = candidate
        return list(unique.values())

    def category_preference(self, category: str) -> int:
        row = self.connection.execute(
            "SELECT keep_count, discard_count FROM category_preferences WHERE category=?",
            (str(category or ""),),
        ).fetchone()
        return (int(row["keep_count"]) - int(row["discard_count"])) if row else 0

    def record_duplicate_choice(self, content_hash: str, keep: dict, discarded: list[dict]):
        now = self._now()
        keep_category = str(keep.get("category") or "")
        with self.connection:
            self.connection.execute("BEGIN IMMEDIATE")
            if keep_category:
                self.connection.execute(
                    """INSERT INTO category_preferences(category, keep_count, discard_count, updated_at)
                       VALUES(?, 1, 0, ?) ON CONFLICT(category) DO UPDATE SET
                       keep_count=keep_count + 1, updated_at=excluded.updated_at""",
                    (keep_category, now),
                )
            for item in discarded:
                category = str(item.get("category") or "")
                if category:
                    self.connection.execute(
                        """INSERT INTO category_preferences(category, keep_count, discard_count, updated_at)
                           VALUES(?, 0, 1, ?) ON CONFLICT(category) DO UPDATE SET
                           discard_count=discard_count + 1, updated_at=excluded.updated_at""",
                        (category, now),
                    )
            self.connection.execute(
                """INSERT INTO duplicate_decisions(content_hash, preferred_category, preferred_path, decided_at)
                   VALUES(?, ?, ?, ?) ON CONFLICT(content_hash) DO UPDATE SET
                   preferred_category=excluded.preferred_category,
                   preferred_path=excluded.preferred_path, decided_at=excluded.decided_at""",
                (content_hash, keep_category or None, keep["path"], now),
            )

    def relink_duplicate_path(self, content_hash: str, old_path: str, keep_path: str):
        self.connection.execute(
            "UPDATE media SET path=?, updated_at=? WHERE content_hash=? AND path=?",
            (keep_path, self._now(), content_hash, old_path),
        )

    def record_failure(self, clip: Clip, media: Media, error: str, *, retrying: bool = False):
        """Persist an error before logging; retain ownership throughout a retry."""
        with self.connection:
            self.connection.execute("BEGIN IMMEDIATE")
            self.connection.execute(
                """UPDATE media SET status=?, owner_pid=?, error=?, updated_at=?,
                                    attempts=attempts + ?
                   WHERE studio_id=? AND clip_id=? AND role=? AND url=?""",
                ("processing" if retrying else "failed", os.getpid() if retrying else None,
                 error, self._now(), int(retrying), clip.studio_id, clip.id, media.role, media.url),
            )
            # finish_clip() restores 'complete' if the retry recovers. Until
            # then even an interruption during console output retains failure
            # history and puts this clip behind unattempted clips next time.
            self.mark_clip_failed(clip, error)

    def successful_media(self, clip: Clip, media: Media) -> dict | None:
        row = self.connection.execute(
            "SELECT * FROM media WHERE studio_id=? AND clip_id=? AND role=? AND url=?",
            (clip.studio_id, clip.id, media.role, media.url),
        ).fetchone()
        if not row or row["status"] != "success" or not row["path"]:
            return None
        path = Path(row["path"])
        if not path.is_file():
            return None
        return {key: row[key] for key in row.keys() if row[key] is not None}

    def successful_media_for_role(self, clip: Clip, role: str) -> dict | None:
        row = self.connection.execute(
            "SELECT * FROM media WHERE studio_id=? AND clip_id=? AND role=? AND status='success' "
            "ORDER BY updated_at DESC LIMIT 1", (clip.studio_id, clip.id, role)
        ).fetchone()
        if not row or not row["path"] or not Path(row["path"]).is_file():
            return None
        return {key: row[key] for key in row.keys() if row[key] is not None}

    def mark_clip_failed(self, clip: Clip, error: str):
        self.connection.execute(
            "UPDATE clips SET status='failed', updated_at=? WHERE studio_id=? AND clip_id=?",
            (self._now(), clip.studio_id, clip.id),
        )

    def finish_clip(self, clip: Clip, assets: list[Media]) -> bool:
        if not assets:
            return False
        complete = all(self.successful_media_for_role(clip, media.role) for media in assets)
        self.connection.execute(
            "UPDATE clips SET status=?, updated_at=? WHERE studio_id=? AND clip_id=?",
            ("complete" if complete else "failed", self._now(), clip.studio_id, clip.id),
        )
        return complete

    def failed_clip_ids(self) -> set[tuple[str, str]]:
        rows = self.connection.execute(
            "SELECT studio_id, clip_id FROM clips WHERE status='failed' "
            "UNION SELECT m.studio_id, m.clip_id FROM media m "
            "LEFT JOIN clips c ON c.studio_id=m.studio_id AND c.clip_id=m.clip_id "
            "WHERE m.status='failed' AND COALESCE(c.status, 'failed') <> 'complete'"
        ).fetchall()
        failed = {(str(row["studio_id"]), str(row["clip_id"])) for row in rows}
        # Older releases could exit before recording a failure, leaving only
        # a processing row. Recover that history without touching live owners.
        interrupted = self.connection.execute(
            "SELECT m.studio_id, m.clip_id, m.owner_pid FROM media m "
            "LEFT JOIN clips c ON c.studio_id=m.studio_id AND c.clip_id=m.clip_id "
            "WHERE m.status='processing' AND COALESCE(c.status, 'pending') <> 'complete'"
        ).fetchall()
        owners = {}
        for row in interrupted:
            pid = row["owner_pid"]
            if pid not in owners:
                owners[pid] = self._pid_alive(pid)
            if not owners[pid]:
                failed.add((str(row["studio_id"]), str(row["clip_id"])))
        return failed

    def close(self):
        self.connection.close()


def media_from_raw(raw: dict, base: str) -> list[Media]:
    """Only inspect the selected clip record, never recommendation records."""
    found: list[Media] = []
    seen: set[str] = set()

    def add(value: Any, role: str):
        if not isinstance(value, str) or not value:
            return
        url = urljoin(base, html.unescape(value))
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or url in seen:
            return
        ext = Path(unquote(parts.path)).suffix.lower()
        if ext not in VIDEO_EXTENSIONS | IMAGE_EXTENSIONS:
            return
        if role == "preview" and ext not in VIDEO_EXTENSIONS:
            role = "preview-gif" if ext == ".gif" else "image"
        seen.add(url)
        found.append(Media(url, role))

    for key in ("customPreviewUrl", "cdn_preview_link"):
        add(raw.get(key), "preview")
    for key in ("previewUrl", "gifPreviewUrl"):
        add(raw.get(key), "preview-gif")
    add(raw.get("cdn_previewlg_link"), "thumbnail")
    add(raw.get("previewLink"), "thumbnail" if not any(m.role == "thumbnail" for m in found) else "image")
    for obj in dicts(raw.get("thumbs", {})):
        for value in obj.values():
            add(value, "image")
    for key in ("srcSet", "responsiveSrcset"):
        value = raw.get(key)
        values = [value] if isinstance(value, str) else [v for obj in dicts(value) for v in obj.values()]
        for text in values:
            if isinstance(text, str):
                for entry in text.split(","):
                    add(entry.strip().split(" ")[0], "image")
    # Clip descriptions sometimes contain additional stills or animations.
    class Images(HTMLParser):
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag in ("img", "source", "video"):
                value = a.get("src", a.get("data-src", ""))
                ext = Path(urlsplit(value).path).suffix.lower()
                add(value, "preview-gif" if ext in VIDEO_EXTENSIONS | {".gif"} else "image")
    Images().feed(str(raw.get("description_sanitized") or raw.get("description") or ""))
    return found


def _media_extension(media: Media) -> str:
    return Path(unquote(urlsplit(media.url).path)).suffix.lower()


_STILL_VARIANT_PREFIX = re.compile(
    r"^(?:previewlg|thumb|square_(?:sm|md|lrg|ex_lrg)|rect_(?:sm|md|lrg|ex_lrg))_(.+)$",
    re.I,
)
_RESIZE_QUERY_KEYS = {
    "crop", "dpr", "fit", "h", "height", "q", "quality", "resize", "size", "w", "width",
}


def _still_image_family(media: Media) -> str:
    """Collapse C4S crop/size variants while retaining genuinely different images."""
    parts = urlsplit(media.url)
    path = unquote(parts.path)
    filename = Path(path).name
    known = _STILL_VARIANT_PREFIX.match(filename)
    if known:
        filename = known[1]
    else:
        stem, suffix = os.path.splitext(filename)
        # Common srcset/CDN forms for the same underlying image.
        # A bare numeric suffix can identify a different image, so only strip
        # explicit width/dimension markers here.
        stem = re.sub(r"(?:[-_.](?:w\d{2,5}|\d{2,5}x\d{2,5})|@\d+x)$", "", stem, flags=re.I)
        filename = stem + suffix
    normalized_path = str(Path(path).with_name(filename)).replace("\\", "/")
    query = urlencode([(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
                       if key.casefold() not in _RESIZE_QUERY_KEYS])
    return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), normalized_path, query, ""))


def _image_quality(media: Media, position: int) -> tuple[int, int, int, int]:
    """Rank variants inside one still-image family without downloading all of them."""
    text = unquote(media.url).casefold()
    dimensions = [(int(w), int(h)) for w, h in re.findall(r"(\d{3,5})[x×](\d{3,5})", text)]
    area = max((w * h for w, h in dimensions), default=0)
    # Clips4Sale currently exposes these in descending useful resolution.
    # previewlg is the uncropped 720px image in observed listings; the rect
    # variants follow, while square variants are intentional crops.
    named_quality = 50
    for token, score in (
        ("original", 120), ("previewlg_", 110), ("full", 105),
        ("rect_ex_lrg_", 100), ("rect_lrg_", 90), ("rect_md_", 80),
        ("rect_sm_", 70), ("thumb_", 60), ("square_md_", 40), ("square_sm_", 30),
    ):
        if token in text:
            named_quality = score
            break
    if "@2x" in text or re.search(r"(?:^|[-_.])2x(?:[-_.]|$)", text):
        named_quality += 5
    # Explicit site variant, then measured/encoded area, then semantic role,
    # then discovery order keeps the result deterministic.
    return named_quality, area, int(media.role == "thumbnail"), -position


def _animation_family(media: Media) -> str:
    """Group alternate formats and explicit sizes of the same animation."""
    parts = urlsplit(media.url)
    path = unquote(parts.path)
    stem = os.path.splitext(Path(path).name)[0]
    stem = re.sub(
        r"(?:[-_.](?:w\d{2,5}|\d{2,5}x\d{2,5}|\d{3,4}p|sm|md|lg|lrg|xl|2x)|@\d+x)$",
        "", stem, flags=re.I,
    )
    normalized_path = str(Path(path).with_name(stem)).replace("\\", "/")
    query = urlencode([(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
                       if key.casefold() not in _RESIZE_QUERY_KEYS])
    return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), normalized_path, query, ""))


def _animation_quality(media: Media, position: int) -> tuple[int, int, int, int]:
    text = unquote(media.url).casefold()
    dimensions = [(int(w), int(h)) for w, h in re.findall(r"(\d{3,5})[x×](\d{3,5})", text)]
    area = max((w * h for w, h in dimensions), default=0)
    vertical = max((int(value) for value in re.findall(r"(?:^|[-_.])(\d{3,4})p(?:[-_.]|$)", text)),
                   default=0)
    # Preserve the established GIF preference when no quality signal differs.
    format_preference = int(_media_extension(media) == ".gif")
    return area, vertical, format_preference, -position


def media_for_download(assets: list[Media]) -> list[Media]:
    """Keep each distinct still/animation, but only its best exposed variant."""
    videos = [m for m in assets if m.role == "preview" and _media_extension(m) in VIDEO_EXTENSIONS]
    gif_family = [m for m in assets if m.role == "preview-gif"
                  and _media_extension(m) in (VIDEO_EXTENSIONS | {".gif"})]
    stills = [m for m in assets if m.role in {"image", "thumbnail"}
              and _media_extension(m) in IMAGE_EXTENSIONS]
    selected: list[Media] = []
    if videos:
        # Preserve the site's primary preview preference while still being
        # deterministic if several player fields are exposed.
        selected.append(videos[0])
    if gif_family:
        animation_families: dict[str, list[tuple[int, Media]]] = {}
        for position, media in enumerate(gif_family):
            animation_families.setdefault(_animation_family(media), []).append((position, media))
        for number, family in enumerate(animation_families.values(), 1):
            ranked = sorted(family, key=lambda pair: _animation_quality(pair[1], pair[0]), reverse=True)
            best = ranked[0][1]
            alternates = tuple(item.url for _, item in ranked[1:] if item.url != best.url)
            role = "preview-gif" if number == 1 else f"preview-gif-{number}"
            selected.append(Media(best.url, role, alternates))
    if stills:
        families: dict[str, list[tuple[int, Media]]] = {}
        for position, media in enumerate(stills):
            families.setdefault(_still_image_family(media), []).append((position, media))
        image_number = 1
        thumbnail_used = False
        for family in families.values():
            ranked = sorted(family, key=lambda pair: _image_quality(pair[1], pair[0]), reverse=True)
            best = ranked[0][1]
            alternates = tuple(item.url for _, item in ranked[1:] if item.url != best.url)
            if not thumbnail_used and any(item.role == "thumbnail" for _, item in family):
                role = "thumbnail"
                thumbnail_used = True
            else:
                role = f"image-{image_number}"
                image_number += 1
            selected.append(Media(best.url, role, alternates))
    # URL-level de-duplication also covers a site that exposes the same file
    # once as a thumbnail and once through a responsive image field.
    unique: list[Media] = []
    seen: set[str] = set()
    for media in selected:
        if media.url not in seen:
            unique.append(media)
            seen.add(media.url)
    return unique


def old_variant_cleanup_plan(ledger: DownloadDatabase, output: Path,
                             max_hash_distance: int | None = None, progress=None,
                             clip_key: tuple[str, str] | None = None) -> list[dict]:
    """Find lower-quality saved stills that belong to the same site image family.

    Separate source images remain separate groups. GIF/video animations are not
    queried, so the cleanup can never mistake an animation for a still variant.
    """
    output = output.expanduser().resolve()
    if max_hash_distance is None:
        max_hash_distance = int(load_config().get("image_similarity_hamming", DEFAULT_IMAGE_HASH_DISTANCE))
    by_clip: dict[tuple[str, str], dict[str, dict]] = {}
    rows = (ledger.successful_still_media_for_clip(*clip_key)
            if clip_key else ledger.successful_still_media())
    total_rows = len(rows)
    for row_index, row in enumerate(rows, 1):
        path = Path(str(row.get("path") or "")).expanduser()
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if not resolved.is_file() or resolved.parent != output:
            continue
        extension = resolved.suffix.casefold()
        if extension not in IMAGE_EXTENSIONS or extension == ".gif":
            continue
        media = Media(str(row.get("url") or ""), str(row.get("role") or "image"))
        family = _still_image_family(media)
        key = (str(row["studio_id"]), str(row["clip_id"]))
        candidate = dict(row)
        candidate["path"] = str(resolved)
        candidate["family"] = family
        try:
            current_mtime = resolved.stat().st_mtime_ns
            cached_hashes = row.get("visual_hashes")
            if cached_hashes and row.get("mtime_ns") == current_mtime:
                candidate["visual_hashes"] = json.loads(cached_hashes) if isinstance(cached_hashes, str) else cached_hashes
            else:
                candidate["visual_hashes"] = image_visual_hashes(resolved)
            from PIL import Image
            with Image.open(resolved) as image:
                actual_area = int(image.width) * int(image.height)
        except Exception:
            candidate["visual_hashes"] = {}
            actual_area = int(row.get("width") or 0) * int(row.get("height") or 0)
        candidate["quality"] = (actual_area, *_image_quality(media, 0), resolved.stat().st_size)
        # A legacy ledger can mention one physical file more than once. Treat
        # the file as one candidate so it can never be recycled as its own duplicate.
        existing = by_clip.setdefault(key, {}).get(str(resolved).casefold())
        if not existing or candidate["quality"] > existing["quality"]:
            by_clip[key][str(resolved).casefold()] = candidate
        if progress and (row_index == 1 or row_index % 5 == 0 or row_index == total_rows):
            progress(row_index, total_rows)

    plan = []
    for key, paths in by_clip.items():
        candidates = list(paths.values())
        if len(candidates) < 2:
            continue
        parents = list(range(len(candidates)))

        def root(index):
            while parents[index] != index:
                parents[index] = parents[parents[index]]
                index = parents[index]
            return index

        def union(first, second):
            left, right = root(first), root(second)
            if left != right:
                parents[right] = left

        for first in range(len(candidates)):
            for second in range(first + 1, len(candidates)):
                left, right = candidates[first], candidates[second]
                same_url_design = left["family"] == right["family"]
                distance = visual_hash_distance(left["visual_hashes"], right["visual_hashes"])
                if same_url_design or (distance is not None and distance <= max_hash_distance):
                    union(first, second)
        groups: dict[int, list[dict]] = {}
        for index, candidate in enumerate(candidates):
            groups.setdefault(root(index), []).append(candidate)
        for group in groups.values():
            if len(group) < 2:
                continue
            ranked = sorted(group, key=lambda item: item["quality"], reverse=True)
            plan.append({
                "studio_id": key[0],
                "clip_id": key[1],
                "family": ranked[0]["family"],
                "matched_by": "crop-aware visual hash" if len({item["family"] for item in group}) > 1
                              else "Clips4Sale image family",
                "keep": ranked[0],
                "recycle": ranked[1:],
            })
    return sorted(plan, key=lambda item: (item["studio_id"], item["clip_id"], item["family"]))


def clean_old_variants(ledger: DownloadDatabase, output: Path, *, input_fn=input) -> dict:
    """Preview and optionally recycle lower-resolution copies of the same still."""
    plan = old_variant_cleanup_plan(ledger, output)
    files = [row for group in plan for row in group["recycle"]]
    result = {"groups": len(plan), "candidates": len(files), "recycled": [], "errors": []}
    if not files:
        print(terminal_text("🧹 Old-image cleanup: no redundant saved variants were found."))
        return result

    print(terminal_text(f"\n🧹 Old-image cleanup preview: {len(files)} lower-quality files in "
                        f"{len(plan)} same-image groups:"))
    for group in plan:
        print(terminal_text(f"  🎬 Clip {group['clip_id']} — keep: {Path(group['keep']['path']).name}"))
        for row in group["recycle"]:
            print(terminal_text(f"     ♻️ recycle: {Path(row['path']).name}"))
    if not getattr(sys.stdin, "isatty", lambda: False)() and input_fn is input:
        print(terminal_text("Preview only: interactive confirmation is required to use the Recycle Bin."))
        result["preview_only"] = True
        return result
    print("  [1] Leave every file in place")
    print("  [2] Send only the listed lower-quality variants to the Recycle Bin")
    try:
        approved = input_fn("Choose 1 or 2 [1]: ").strip() == "2"
    except EOFError:
        approved = False
    if not approved:
        result["preview_only"] = True
        return result

    try:
        from send2trash import send2trash
    except ImportError as exc:
        raise DownloadError("Old-image cleanup requires send2trash so files are never permanently deleted. "
                            "Install it with: python -m pip install send2trash") from exc
    for group in plan:
        for row in group["recycle"]:
            path = Path(row["path"])
            try:
                send2trash(str(path))
                ledger.mark_media_recycled(row)
                result["recycled"].append(str(path))
                print(terminal_text(f"  ✅ Recycled: {path.name}"))
            except Exception as exc:
                message = f"{path}: {exc}"
                result["errors"].append(message)
                print(terminal_text(f"  ⚠️ Kept because recycling failed: {message}"), file=sys.stderr)
    return result


class CaptureWriter(io.TextIOBase):
    """Keep the latest tqdm frame so it can be positioned at the terminal bottom."""
    def write(self, text):
        self.latest = text
        return len(text)

    def __init__(self):
        self.latest = ""

    def flush(self):
        return None


def restore_default_sigint_handler():
    """Keep shared console helpers from turning Ctrl+C into exit status 0."""
    try:
        signal.signal(signal.SIGINT, signal.default_int_handler)
    except ValueError:
        # An embedding application may call this from a non-main thread.
        pass


class ProgressPanel:
    """Keep one global bar and one reusable per-transfer bar on fixed rows."""
    RESIZE_POLL_SECONDS = 0.2
    ANSI_SEQUENCE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
    ACTIVITY_TIME = re.compile(r"\bat \d{1,2}:\d{2}(?:AM|PM)\b")
    ACTIVITY_TIME_COLOUR = "1;38;2;255;220;70"  # bold gold

    def __init__(self, log_file=None):
        try:
            from clairecjs_utils.claire_progressbar import RainbowTqdm, rainbow_hex
            from tqdm.utils import disp_len
        except ImportError as exc:
            raise DownloadError("Install/use clairecjs_utils in C:\\clairecjs_utils and install tqdm. "
                                "The shared rainbow bar is required.") from exc
        # The shared statusbar import may install its own SIGINT handler;
        # restore the downloader's resumable-run policy after that import.
        restore_default_sigint_handler()
        if RainbowTqdm is None:
            raise DownloadError("Install tqdm to use the shared rainbow progress bar.")
        self.rainbow_hex = rainbow_hex
        self._tqdm_width = disp_len
        stderr_tty = bool(getattr(sys.stderr, "isatty", lambda: False)())
        stdout_tty = bool(getattr(sys.stdout, "isatty", lambda: False)())
        # Some Windows launchers expose stdout as the console but pipe stderr.
        # Prefer the interactive stream so the fixed rows and colors are not
        # silently disabled just because diagnostics use stderr.
        self.stream = sys.stderr if stderr_tty else sys.stdout
        self.stderr_tty = stderr_tty
        self.stdout_tty = stdout_tty
        # Windows Terminal/ConPTY supports ANSI even when TERM is unset or
        # classic console-mode probing is unavailable. Only an explicit
        # C4SDL_NO_ANSI request disables the fixed-row renderer. C4SDL_FORCE_ANSI
        # is useful for terminal wrappers that report both streams as pipes.
        self.ansi = ((self.stream.isatty() or os.environ.get("C4SDL_FORCE_ANSI"))
                      and not os.environ.get("C4SDL_NO_ANSI")
                      and (os.name == "nt" or os.environ.get("TERM") != "dumb"))
        self.console_mode = None
        if self.ansi and os.name == "nt":
            # A ConPTY stream can be ANSI-capable without exposing a classic
            # console handle. Keep ANSI enabled when probing is unavailable.
            try:
                kernel = ctypes.windll.kernel32
                kernel.GetStdHandle.restype = ctypes.c_void_p
                handle = kernel.GetStdHandle(-12 if self.stream is sys.stderr else -11)
                mode = ctypes.c_ulong()
                if kernel.GetConsoleMode(ctypes.c_void_p(handle), ctypes.byref(mode)):
                    if kernel.SetConsoleMode(ctypes.c_void_p(handle), mode.value | 4):
                        self.console_mode = (handle, mode.value)
            except (AttributeError, OSError):
                pass
        self.total_writer = CaptureWriter()
        self.total = RainbowTqdm(total=None, desc="🌈 Discovering", file=self.total_writer,
                                 leave=False, disable=False, dynamic_ncols=False)
        self.scope_label = "Job"
        self._eta_samples: list[float] = []
        self._eta_last_update = time.monotonic()
        self._eta_last_was_representative = False
        self.transient: tuple[str, float, float] | None = None
        self.status = "Loading listing"
        self._last_activity = time.monotonic()
        self.columns = 0
        self.rows = 0
        self.scroll_bottom = 0
        self.log_file = log_file
        self.plain_width = 0
        self._lock = threading.RLock()
        self._closed = False
        self._stop_resize = threading.Event()
        self._resize_thread = None
        if self.ansi or self.stream.isatty():
            # The main thread may be waiting for a browser/HTTP request. Only
            # terminal sizing/rendering happens here, never browser or DB work.
            self._resize_thread = threading.Thread(target=self._watch_resize,
                                                   name="c4sdl-terminal-resize", daemon=True)
            self._resize_thread.start()

    def set_total(self, total: int, desc="Total previews"):
        with self._lock:
            self.total.reset(total=total)
            self.total.set_description_str(f"🌈 {desc}", refresh=False)
            self._eta_samples.clear()
            self._eta_last_update = time.monotonic()
            self._eta_last_was_representative = False
            lowered = str(desc).casefold()
            self.scope_label = str(desc).split(' • ', 1)[-1] if ' • ' in str(desc) else ("Studio" if "studio" in lowered else ("Category" if "categor" in lowered else "Job"))
            self.draw()

    def advance_total(self, amount: int = 1, *, representative: bool = True):
        """Advance overall progress and feed only real work into its ETA model."""
        with self._lock:
            now = time.monotonic()
            interval = max(0.0, now - self._eta_last_update)
            self._eta_last_update = now
            self.total.update(amount)
            if representative and interval >= 0.01:
                self._eta_samples.append(interval / max(1, amount))
                self._eta_samples[:] = self._eta_samples[-20:]
            elif not representative and self._eta_last_was_representative and self._eta_samples:
                # A known-complete item immediately after real work may contain
                # the preceding clip's scheduled pause. Attribute that elapsed
                # time to the real clip instead of pretending the skip was slow.
                self._eta_samples[-1] += interval
            self._eta_last_was_representative = representative
            self.draw()

    def _eta_remaining_seconds(self) -> float | None:
        total = self.total.total
        current = self.total.n
        if not total or current >= total or len(self._eta_samples) < 3:
            return None
        # A 20-item moving window follows the current workload instead of old
        # fast resume skips. Keep every real interval: long downloads and
        # deliberate pacing pauses are part of the actual completion time.
        seconds_per_item = sum(self._eta_samples) / len(self._eta_samples)
        return max(0.0, (total - current) * seconds_per_item)

    def _visual_progress(self, now: float | None = None) -> float:
        """Estimate only the bar fill; counters remain verified completions."""
        completed = float(self.total.n or 0)
        total = self.total.total
        if not total or completed >= total or len(self._eta_samples) < 3:
            return completed
        if not self._eta_last_was_representative:
            return completed
        seconds_per_item = sum(self._eta_samples) / len(self._eta_samples)
        if seconds_per_item <= 0:
            return completed
        elapsed = max(0.0, (time.monotonic() if now is None else now) - self._eta_last_update)
        # Never visually complete an item until it actually completes.
        return min(float(total), completed + min(0.9, elapsed / seconds_per_item * 0.9))

    @classmethod
    def _display_width(cls, text: str) -> int:
        width = 0
        for char in cls.ANSI_SEQUENCE.sub("", text):
            if unicodedata.combining(char) or char in ("\ufe0e", "\ufe0f", "\u200d"):
                continue
            width += 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
        return width

    @classmethod
    def _clip_line(cls, text: str, columns: int) -> str:
        if columns <= 0:
            return ""
        text = cls.ANSI_SEQUENCE.sub("", str(text))
        text = terminal_text(re.sub(r"[\x00-\x1f\x7f]", " ", text), sys.stderr)
        if cls._display_width(text) <= columns:
            return text
        output, used = [], 0
        for char in text:
            char_width = 0 if unicodedata.combining(char) or char in ("\ufe0e", "\ufe0f", "\u200d") else (
                2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
            )
            if used + char_width > max(0, columns - 1):
                break
            output.append(char)
            used += char_width
        return "".join(output) + "…"

    def _colour_line(self, text: str, category: str | None = None) -> str:
        if not self.ansi:
            return text
        message = category or text
        if message.startswith("❌") or any(token in message for token in ("Media error:", "Clip error:")):
            colour = "1;38;2;255;100;115"  # errors: red
        elif message.startswith(("⚠", "🔁", "⏳", "🔒")):
            colour = "38;2;255;205;90"  # warnings/retries/waits: amber
        elif message.startswith(("✅", "📥 Saved:", "💾")):
            colour = "38;2;100;240;155"  # saved/ready: green
        elif message.startswith("↩"):
            colour = "38;2;110;175;195"  # reused: muted cyan
        elif message.startswith(("🎬", "🌈", "🏷", "🗃")):
            colour = "1;38;2;220;150;255"  # clip headings/cache/global: violet
        else:
            colour = "38;2;105;210;255"  # browser/transfer/info: blue
        # Keep activity timestamps visually stable even though the surrounding
        # line changes color by message type. Resume the base color afterward
        # in case a caller later appends text beyond the timestamp.
        coloured = self.ACTIVITY_TIME.sub(
            lambda match: (f"\x1b[{self.ACTIVITY_TIME_COLOUR}m{match.group(0)}"
                           f"\x1b[{colour}m"),
            text,
        )
        return f"\x1b[{colour}m{coloured}\x1b[0m"

    def _progress_line(self, label: str, current: float, total: float | None, columns: int,
                       *, eta_seconds: float | None = None, visual_current: float | None = None) -> str:
        # Reserve one right-edge cell, as PAFPlayer does, to prevent terminal
        # autowrap from scrolling the bottom status row into the history.
        available = max(0, columns - 1)
        if not available:
            return ""
        if total and total > 0:
            fraction = min(1.0, max(0.0, current / total))
            percent = f"{fraction * 100:3.0f}%"
            count = f"{current / 1048576:.1f}/{total / 1048576:.1f} MB" if label.startswith("📥") else f"{current:,.0f}/{total:,.0f}"
        else:
            fraction = 0.0
            percent = "   "
            count = (f"{current / 1048576:.1f} MB downloaded" if label.startswith("📥")
                     else f"{current:,.0f} found")
        eta = ""
        if eta_seconds is not None and total and current < total:
            remaining = max(0.0, eta_seconds)
            if remaining >= 86400:
                eta = f"ETA:{remaining / 86400:.1f}d"
            elif remaining >= 3600:
                eta = f"ETA:{remaining / 3600:.1f}hr"
            elif remaining >= 60:
                eta = f"ETA:{remaining / 60:.1f}m"
            else:
                eta = f"ETA:{max(1, round(remaining))}s"
        suffix = f" {count}" if count else ""
        if available < 8:
            return self._clip_line(percent.strip() or "…", available).ljust(available)
        if available < self._display_width(suffix) + 14:
            suffix = ""
        # Bound long filenames rather than the bar. All remaining columns go
        # to Claire's shared tqdm renderer, with no fixed 40-cell bar limit.
        label_room = max(0, min(available // 2,
                                available - self._display_width(suffix) - 14))
        category = label
        label = re.sub(r"\s+", " ", label).strip()
        if label.startswith("🌈 v") and "Global" in label:
            label = label.replace("Global", self.scope_label)
        if label.startswith("🌈 v0."):
            label = "🌈 v" + label[5:]
        label = self._clip_line(label, label_room)
        for opener, closer in [('(', ')'), ('[', ']'), ('{', '}')]:
            if label.count(opener) > label.count(closer):
                label = label.replace(opener, '')
        prefix = (label + " " if label else "") + (f"[{eta}] " if eta else "") + percent + " "
        # tqdm versions that count combining marks/emoji selectors as cells
        # need this adjustment so Unicode labels still occupy the exact width.
        width_adjustment = self._tqdm_width(prefix + suffix) - self._display_width(prefix + suffix)
        visual_fraction = fraction if visual_current is None or not total else min(1.0, max(0.0, visual_current / total))
        rendered = self.total.format_meter(
            n=visual_fraction, total=1, elapsed=0, ncols=available + width_adjustment,
            prefix=self._colour_line(prefix, category), count=self._colour_line(suffix, category),
            bar_format="{desc}{bar}{count}", ascii="─━",
            colour=None,
        )
        if self.ansi:
            phase = time.monotonic() * 0.18
            position = 0
            def rainbow_cell(match):
                nonlocal position
                rgb = self.rainbow_hex(phase + position / 30).lstrip('#')
                position += 1
                return f'\x1b[38;2;{int(rgb[0:2],16)};{int(rgb[2:4],16)};{int(rgb[4:6],16)}m{match.group(0)}'
            rendered = re.sub('[─━]', rainbow_cell, rendered) + '\x1b[0m'
        return rendered

    def transfer_progress(self, current: int, total: int, label: str):
        with self._lock:
            self._last_activity = time.monotonic()
            self.transient = (label, float(current), float(total) if total > 0 else 0.0)
            self.draw()

    def draw_status(self, text: str):
        """Update the reusable transient row without printing a new line."""
        with self._lock:
            self._last_activity = time.monotonic()
            self.status = text
            self.transient = None
            self.draw()

    def _terminal_size(self) -> tuple[int, int]:
        # Ask the output device first; inherited COLUMNS/LINES environment
        # variables may describe the window before it was resized.
        for stream in (self.stream, sys.__stdout__, sys.__stderr__):
            try:
                size = os.get_terminal_size(stream.fileno())
                if size.columns > 0 and size.lines > 0:
                    return size.columns, size.lines
            except (AttributeError, OSError, ValueError):
                pass
        cols, rows = shutil.get_terminal_size((100, 30))
        return max(1, cols), max(1, rows)

    def _watch_resize(self):
        while not self._stop_resize.wait(1 / 120 if self.ansi else self.RESIZE_POLL_SECONDS):
            try:
                with self._lock:
                    if self._closed:
                        return
                    size = self._terminal_size()
                    if self.ansi or size != (self.columns, self.rows):
                        self._draw_locked(size)
            except (OSError, ValueError):
                # A closed output pipe must not keep a dead renderer running.
                return

    def _reflow_locked(self, cols: int, rows: int):
        if (cols, rows) == (self.columns, self.rows):
            return
        if self.ansi:
            # Like PAFPlayer, use today's viewport, clear the old/new bottom
            # footprints in place, and avoid LF/IL/DL during layout changes.
            old_footprint = {self.rows - 1, self.rows} if self.scroll_bottom else set()
            new_footprint = {rows - 1, rows} if rows >= 5 else set()
            clear = "".join(f"\x1b[{row};1H\x1b[2K"
                            for row in sorted(old_footprint | new_footprint) if 1 <= row <= rows)
            self.stream.write("\x1b[r" + clear)
            if rows >= 5:
                self.stream.write(f"\x1b[1;{rows - 2}r")
        self.columns, self.rows = cols, rows
        self.scroll_bottom = rows - 2 if self.ansi and rows >= 5 else 0
        self.plain_width = 0

    def draw(self):
        with self._lock:
            self._draw_locked(self._terminal_size())

    def _draw_locked(self, size: tuple[int, int]):
        if self._closed:
            return
        cols, rows = size
        self._reflow_locked(cols, rows)
        total_text = self._progress_line(
            self.scope_label, self.total.n, self.total.total, cols,
            eta_seconds=self._eta_remaining_seconds(),
            visual_current=self._visual_progress(),
        )
        if self.transient:
            label, current, total = self.transient
            age = int(time.monotonic() - self._last_activity)
            if not total and age >= 2:
                label = f'{label} • last update {age}s ago'
            # The transient row already shows exact remaining seconds for waits.
            # Transfers and scans use their own counts; a second ETA here used
            # the studio timer and was both redundant and mathematically wrong.
            transient_text = self._progress_line(label, current, total or None, cols)
        else:
            age = int(time.monotonic() - self._last_activity)
            activity = self.status + (f' • last update {age}s ago' if age >= 2 else '')
            transient_text = self._colour_line(self._clip_line(activity, cols - 1), self.status)
        if self.ansi and rows >= 5:
            # Absolute placement also avoids a stale saved cursor after reflow.
            # Always park the cursor inside the log region afterwards.
            self.stream.write(f"\x1b[{rows - 1};1H\x1b[2K{transient_text}"
                              f"\x1b[{rows};1H\x1b[2K{total_text}"
                              f"\x1b[{self.scroll_bottom};1H")
            self.stream.flush()
        elif self.stream.isatty():
            plain_total = re.sub(r"\x1b\[[0-9;]*m", "", total_text)
            plain_transient = re.sub(r"\x1b\[[0-9;]*m", "", transient_text)
            combined = self._clip_line(plain_total + " | " + plain_transient, max(1, cols - 1))
            self.stream.write("\r" + combined + " " * max(0, self.plain_width - self._display_width(combined)))
            self.plain_width = self._display_width(combined)
            self.stream.flush()

    def log(self, text: str):
        with self._lock:
            if self._closed:
                return
            self._last_activity = time.monotonic()
            plain = self.ANSI_SEQUENCE.sub("", str(text))
            if self.log_file:
                self.log_file.write(f"{datetime.now().isoformat(timespec='seconds')} {plain}\n")
                self.log_file.flush()
            cols, rows = self._terminal_size()
            self._reflow_locked(cols, rows)
            safe = self._clip_line(plain, cols - 1)
            if self.ansi and self.scroll_bottom:
                self.stream.write(f"\x1b[{self.scroll_bottom};1H\x1b[2K")
            elif self.stream.isatty():
                self.stream.write("\r" + " " * self.plain_width + "\r")
            print(self._colour_line(safe, plain), file=self.stream, flush=True)
            self._draw_locked((cols, rows))

    def wait(self, seconds: float, pump=None, label="next clip", title=None):
        start = time.monotonic()
        try:
            while True:
                elapsed = min(seconds, time.monotonic() - start)
                with self._lock:
                    remaining = max(0, math.ceil(seconds - elapsed))
                    self.transient = (f"⏳⌛ Waiting for {label}: {remaining}s", elapsed, seconds)
                    self.draw()
                set_console_title(f"{title or 'Clips4Sale Downloader'} v{VERSION} — waiting {remaining}s")
                if elapsed >= seconds:
                    break
                pause = min(0.2, seconds - elapsed)
                pump(pause * 1000) if pump else time.sleep(pause)
        finally:
            with self._lock:
                self.transient = None
                self.draw()
            set_console_title(f"{title or 'Clips4Sale Downloader'} v{VERSION} — downloading")

    def close(self):
        self._stop_resize.set()
        if self._resize_thread is not None and threading.current_thread() is not self._resize_thread:
            self._resize_thread.join(timeout=1)
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self.total.close()
            if self.ansi:
                cols, rows = self._terminal_size()
                self._reflow_locked(cols, rows)
                self.stream.write("\x1b[0m\x1b[r\x1b[?25h")
                if self.scroll_bottom:
                    self.stream.write(f"\x1b[{rows - 1};1H\x1b[2K\x1b[{rows};1H\x1b[2K"
                                      f"\x1b[{rows};1H\r\n")
                else:
                    self.stream.write(f"\x1b[{rows};1H\x1b[2K\r\n")
                self.stream.flush()
            if self.console_mode:
                ctypes.windll.kernel32.SetConsoleMode(ctypes.c_void_p(self.console_mode[0]), self.console_mode[1])
            elif self.stream.isatty() and not self.ansi:
                self.stream.write("\r" + " " * self.plain_width + "\r")
                self.stream.flush()


def open_run_log() -> tuple[Path | None, Any | None]:
    """Create one collision-safe text log in the shared C4SDL log folder."""
    LOG_DIRECTORY.mkdir(parents=True, exist_ok=True)
    stem = LOG_DIRECTORY / f"clips4sale-{datetime.now():%Y%m%d-%H%M%S-%f}-{os.getpid()}.log"
    while True:
        target = collision_path(stem)
        try:
            return target, target.open("x", encoding="utf-8")
        except FileExistsError:
            continue


SNAPSHOT_JS = """() => ({
  hydration: window.__remixContext || {},
  title: document.querySelector('h1')?.textContent || '',
  links: Array.from(document.querySelectorAll('[data-testid^="storeClips_"][data-testid$="-clip-link"]')).map(a => ({
    url: a.href, title: a.textContent.trim(),
    resolution_text: a.closest('[data-testid$="-clip"]')?.textContent || ''
  })),
  height: document.documentElement.scrollHeight,
  bottom: window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 6,
  loading: Array.from(document.querySelectorAll('[data-testid="loader"], [aria-busy="true"]'))
    .some(e => e.getBoundingClientRect().height > 0 && getComputedStyle(e).visibility !== 'hidden')
})"""


def longest_consecutive_cached(clip_ids: list[str], cached_ids: set[str]) -> int:
    """Return the longest run of cached IDs in current listing order."""
    longest = current = 0
    for clip_id in clip_ids:
        if clip_id in cached_ids:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    return longest


def goto(page, url: str, headless: bool, pause: bool = False, pacer: DownloadPacer | None = None):
    def navigate():
        if pacer is not None:
            pacer.shared_turn("page request")
        response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
        if page.url.casefold() == "about:blank":
            raise DownloadError(f"The browser stayed on about:blank instead of opening: {url}")
        if response and response.status == 429:
            raise SiteBlocked("The site returned HTTP 429 (rate limit). Stop and try again later.")
        if response and response.status >= 400:
            raise SiteBlocked(f"The page returned HTTP {response.status}: {url}")

    navigate()
    def needs_login():
        path = urlsplit(page.url).path.casefold()
        return bool(re.search(r"/(?:login|signin|sign-in|verify-age)(?:/|$)", path))

    login_redirect = needs_login()
    if login_redirect and not headless and not pause:
        print(terminal_text("🔐 Login redirect detected; checking whether the saved session recovers automatically..."),
              file=sys.stderr, flush=True)
        page.wait_for_timeout(2000)
        if needs_login():
            navigate()
            page.wait_for_timeout(1000)
        login_redirect = needs_login()
    if pause or (login_redirect and not headless):
        if login_redirect:
            prompt = ("The browser is showing a login/verification page. Complete it in the browser, "
                      "then press Enter; the original URL will be reopened: ")
        else:
            prompt = ("Complete any site prompts in the browser, then press Enter; "
                      "the original URL will be reopened: ")
        input(prompt)
        # Authentication commonly redirects away from the listing. Always
        # reactivate the URL the user supplied after the manual step.
        navigate()
    elif not headless:
        if pacer is not None:
            pacer.browser_pause(page, 1.0)
        else:
            page.wait_for_timeout(1000)


def discover(page, url: str, args, panel: ProgressPanel,
             pacer: DownloadPacer | None = None, *, previous_clips: list[Clip] | None = None,
             previous_scroll_steps: int | None = None) -> tuple[list[Clip], str, str]:
    pacer = pacer or DownloadPacer(panel)
    studio_id = re.search(r"/studio/(\d+)", urlsplit(url).path)[1]
    category_match = re.search(r"/Cat(\d+)-([^/]+)", urlsplit(url).path, re.I)
    category_id = category_match[1] if category_match else None
    known: dict[str, Clip] = {}
    records: dict[str, dict] = {}
    pending: set = set()
    network_error: list[str] = []
    studio = ""
    category = ("All Categories" if not category_match or category_match[1] == "0"
                else unquote(category_match[2]).replace("-", " ").title() if category_match else "")
    category_filter_enabled = bool(category_id and category_id != "0")
    prior_clips = list(previous_clips or [])
    prior_ids = {clip.id for clip in prior_clips}
    newest_first = bool(re.search(r"(?:display_order_desc|newest|latest)", url, re.I))
    listing_order: list[str] = []
    scroll_steps = 0
    incremental_reason = ""

    def receive(response):
        if response.request.resource_type not in ("xhr", "fetch"):
            return
        # Ads must not turn a complete listing into an error.
        host = urlsplit(response.url).hostname or ""
        if host != "clips4sale.com" and not host.endswith(".clips4sale.com"):
            return
        if response.status in (403, 429) or response.status >= 500:
            network_error.append(f"Listing request returned HTTP {response.status}.")
        if "json" in response.headers.get("content-type", ""):
            try:
                for obj in dicts(response.json()):
                    if (obj.get("clipId") or obj.get("id")) and obj.get("title"):
                        records[str(obj.get("clipId", obj.get("id")))] = obj
            except Exception:
                pass

    def started(request):
        host = urlsplit(request.url).hostname or ""
        if request.resource_type in ("xhr", "fetch") and (host == "clips4sale.com" or host.endswith(".clips4sale.com")):
            pending.add(request)

    def ended(request):
        pending.discard(request)

    page.on("response", receive)
    page.on("request", started)
    page.on("requestfinished", ended)
    page.on("requestfailed", ended)
    try:
        # Reused logins should begin scrolling without a hidden Enter gate.
        # goto still pauses on a real login redirect; explicit manual setup
        # remains available for same-URL overlays via --pause-before-scrape.
        goto(page, url, args.headless, pause=getattr(args, "pause_before_scrape", False), pacer=pacer)
        panel.status = "🧭 Discovering clips; starting the studio scan"
        panel.draw()
        stable = 0
        previous = None
        for step in range(args.max_scrolls):
            snapshot = page.evaluate(SNAPSHOT_JS)
            data = listing_data(snapshot["hydration"], studio_id)
            studio = data.get("title") or studio or snapshot["title"]
            for entry in data.get("categories", []):
                if str(entry.get("id")) == category_id:
                    category = str(entry.get("name") or category).title()
            for raw in data.get("clips", []):
                records[str(raw.get("clipId", raw.get("id")))] = raw
            visible = snapshot["links"]
            # Initial server data also supports rendering delays and virtualized grids.
            cycle_order = []
            for raw in [*data.get("clips", []), *visible]:
                clip = Clip.from_raw(raw, url)
                if clip and clip.studio_id == studio_id:
                    richer = records.get(clip.id, raw)
                    if (category_filter_enabled and richer.get("categoryId")
                            and str(richer["categoryId"]) != category_id):
                        continue
                    clip = Clip.from_raw(richer, url) or clip
                    known[clip.id] = clip
                    cycle_order.append(clip.id)
            for clip_id in cycle_order:
                if clip_id not in listing_order:
                    listing_order.append(clip_id)
            if network_error:
                raise SiteBlocked(network_error[0] + " Listing may be incomplete; no media were saved.")
            panel.status = f"🧭 Scrolling: {len(known)} clips found; quiet checks {stable}/{args.stable_rounds}"
            panel.total.n = len(known)
            panel.draw()
            if prior_clips and not snapshot["loading"] and not pending:
                cached_streak = longest_consecutive_cached(listing_order, prior_ids)
                required_streak = getattr(args, "rescan_known_streak", RESCAN_KNOWN_STREAK)
                if newest_first and cached_streak >= required_streak:
                    incremental_reason = (f"reached {required_streak} consecutive previously cached clips")
                elif not newest_first and len(known) >= len(prior_clips):
                    incremental_reason = "reached the previous cached clip count"
                elif previous_scroll_steps is not None and scroll_steps >= int(previous_scroll_steps):
                    incremental_reason = "reached the previous scan depth"
                if incremental_reason:
                    panel.log(f"🧭 New-clip scan stopped: {incremental_reason}; "
                              f"{len(known)} fresh listing records checked.")
                    break
            state = (len(known), snapshot["height"])
            if state == previous and snapshot["bottom"] and not pending:
                stable += 1
            else:
                stable = 0
            previous = state
            if stable >= args.stable_rounds:
                if snapshot["loading"]:
                    raise DownloadError("The listing stopped growing but still shows a loader. "
                                        "Retry or increase --stable-rounds/--scroll-delay; no media saved.")
                break
            # Move through the viewport to trigger lazy content, then observe the bottom.
            pacer.shared_turn("listing scroll")
            page.evaluate("window.scrollBy(0, Math.max(500, window.innerHeight * 0.85))")
            scroll_steps += 1
            pacer.browser_pause(page, args.scroll_delay)
        else:
            raise DownloadError("Reached --max-scrolls before the listing finished. No media saved.")
    finally:
        for event, handler in (("response", receive), ("request", started),
                               ("requestfinished", ended), ("requestfailed", ended)):
            page.remove_listener(event, handler)
    if not known:
        raise DownloadError("No clips found. Check the browser for a site prompt or changed page layout.")
    if not studio and not args.studio_name:
        raise DownloadError("Could not identify the studio. Supply --studio-name.")
    fresh_clips = list(known.values())
    new_clip_ids = set(known).difference(prior_ids) if prior_clips else set()
    if prior_clips:
        # Fresh records win so title/category/quality metadata can update;
        # cached records below the old boundary remain available for resume.
        merged = dict(known)
        for clip in prior_clips:
            merged.setdefault(clip.id, clip)
        clips = list(merged.values())
    else:
        clips = fresh_clips
    args._last_discovery_scroll_steps = scroll_steps
    args._last_discovery_incremental = bool(prior_clips)
    args._last_discovery_new_clips = len(new_clip_ids)
    args._last_discovery_stop_reason = incremental_reason
    return clips, args.studio_name or studio, args.category_name or category


def inspect_clip(page, clip: Clip, args, pacer: DownloadPacer | None = None) -> tuple[dict, list[Media]]:
    goto(page, clip.url, args.headless, pacer=pacer)
    if pacer is not None:
        pacer.browser_pause(page, args.page_delay)
    else:
        page.wait_for_timeout(args.page_delay * 1000)
    raw = detail_data(page.evaluate("window.__remixContext || {}"), clip.id)
    if not raw:
        raw = detail_data(hydration_from_html(page.content()), clip.id)
    if not raw:
        raise DownloadError(f"Clip {clip.id}: selected clip data is unavailable; check for a site prompt.")
    merged = {**clip.raw, **raw}
    media = media_from_raw(merged, clip.url)
    # Current clip's VideoObject is a fallback if the player fields change.
    for text in page.locator('script[type="application/ld+json"]').all_text_contents():
        try:
            for obj in dicts(json.loads(text)):
                if obj.get("@type") == "VideoObject" and obj.get("contentUrl"):
                    url = urljoin(clip.url, obj["contentUrl"])
                    if not any(m.url == url for m in media) and Path(urlsplit(url).path).suffix.lower() in VIDEO_EXTENSIONS:
                        media.append(Media(url, "preview"))
        except (json.JSONDecodeError, TypeError):
            continue
    if not media:
        raise DownloadError(f"No public preview or images exposed for clip {clip.id}.")
    return merged, media


def discover_single_clip(page, url: str, args, panel: ProgressPanel,
                         pacer: DownloadPacer | None = None) -> tuple[list[Clip], str, str]:
    """Seed the normal clip pipeline from one detail page without a listing scan."""
    match = CLIP_PATH.search(urlsplit(url).path)
    if not match:
        raise DownloadError(f"Not a Clips4Sale clip URL: {url}")
    studio_id, clip_id = match.groups()
    goto(page, url, args.headless,
         pause=getattr(args, "pause_before_scrape", False), pacer=pacer)
    raw = detail_data(page.evaluate("window.__remixContext || {}"), clip_id)
    if not raw:
        raw = detail_data(hydration_from_html(page.content()), clip_id)
    if not raw:
        raise DownloadError(f"Clip {clip_id}: detail data is unavailable; check login or site prompts.")
    raw = {**raw, "link": url}
    clip = Clip.from_raw(raw, url)
    if clip is None or clip.id != clip_id or clip.studio_id != studio_id:
        raise DownloadError(f"Clip {clip_id}: could not read its title and identity.")
    studio_data = raw.get("studio") if isinstance(raw.get("studio"), dict) else {}
    studio = (args.studio_name or raw.get("studioName") or raw.get("studio_name")
              or raw.get("studioTitle") or studio_data.get("name") or studio_data.get("title")
              or (raw.get("studio") if isinstance(raw.get("studio"), str) else ""))
    if not studio:
        studio = page.evaluate("""studioId => {
            const anchors = [...document.querySelectorAll('a[href]')];
            const link = anchors.find(a => new RegExp('/studio/' + studioId + '/(?![0-9]+(?:/|$))').test(a.pathname));
            return link?.textContent?.trim() || '';
        }""", studio_id)
    studio = str(studio or f"Studio {studio_id}").strip()
    category = args.category_name or "All Categories"
    panel.log(f"🎬 Selected one clip: {clip.title} (studio {studio_id}, clip {clip_id}).")
    return [clip], studio, category


def probe_video(path: Path, ffprobe: str) -> dict:
    result = subprocess.run([ffprobe, "-v", "error", "-show_entries",
                             "format=duration:stream=codec_type,width,height,duration", "-of", "json", str(path)],
                            capture_output=True, text=True, timeout=60, check=False)
    if result.returncode:
        raise DownloadError(f"ffprobe could not read {path.name}")
    info = json.loads(result.stdout)
    streams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
    if not streams:
        raise DownloadError(f"No video stream in {path.name}")
    durations = []
    for item in [info.get("format", {}), *streams]:
        try:
            value = float(item.get("duration", 0))
            if math.isfinite(value) and value > 0:
                durations.append(value)
        except (ValueError, TypeError):
            pass
    if not durations:
        raise DownloadError(f"Cannot determine actual preview duration: {path.name}")
    return {"duration": max(durations), "width": max(s.get("width", 0) for s in streams),
            "height": max(s.get("height", 0) for s in streams)}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _dhash(image, size: int = 16) -> str:
    from PIL import Image
    resampling = getattr(Image, "Resampling", Image).LANCZOS
    gray = image.convert("L").resize((size + 1, size), resampling)
    pixels = list(gray.getdata())
    bits = 0
    for y in range(size):
        offset = y * (size + 1)
        for x in range(size):
            bits = (bits << 1) | int(pixels[offset + x] > pixels[offset + x + 1])
    return f"{bits:0{size * size // 4}x}"


def image_visual_hashes(path: Path) -> dict[str, str]:
    """Create crop-aware hashes so 4:3 crops can match their 16:9 source."""
    from PIL import Image
    with Image.open(path) as source:
        source.seek(0)
        image = source.convert("RGB")
        width, height = image.size
        if width <= 0 or height <= 0:
            raise DownloadError(f"Invalid image dimensions: {path.name}")
        hashes: dict[str, str] = {"full@0.50": _dhash(image)}
        ratios = {"16x9": 16 / 9, "4x3": 4 / 3, "1x1": 1.0}
        for label, ratio in ratios.items():
            current = width / height
            for align in (0.0, 0.25, 0.5, 0.75, 1.0):
                if current > ratio:
                    crop_width = max(1, round(height * ratio))
                    left = round((width - crop_width) * align)
                    box = (left, 0, left + crop_width, height)
                elif current < ratio:
                    crop_height = max(1, round(width / ratio))
                    top = round((height - crop_height) * align)
                    box = (0, top, width, top + crop_height)
                else:
                    box = (0, 0, width, height)
                hashes[f"{label}@{align:.2f}"] = _dhash(image.crop(box))
        return hashes


def visual_hash_distance(first: dict[str, str], second: dict[str, str]) -> int | None:
    distances = []
    for first_key, first_hash in first.items():
        first_family = first_key.split("@", 1)[0]
        for second_key, second_hash in second.items():
            if second_key.split("@", 1)[0] != first_family or len(first_hash) != len(second_hash):
                continue
            try:
                distances.append((int(first_hash, 16) ^ int(second_hash, 16)).bit_count())
            except ValueError:
                continue
    return min(distances) if distances else None


def _video_content_hash(path: Path, ffmpeg: str, fallback_sha256: str) -> str:
    """Hash copied media streams so metadata-only differences still deduplicate."""
    try:
        result = subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-i", str(path),
             "-map", "0:v?", "-map", "0:a?", "-c", "copy", "-f", "hash", "-hash", "sha256", "-"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=180, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "streams:" + fallback_sha256
    match = re.search(r"SHA256=([0-9a-f]{64})", result.stdout, re.I)
    return "streams:" + (match.group(1).lower() if result.returncode == 0 and match else fallback_sha256)


def verify_saved_file(path: Path, role: str, ffprobe: str, ffmpeg: str) -> dict:
    """Verify every saved file and produce the durable portable manifest fields."""
    if not path.is_file():
        raise DownloadError(f"Saved file is missing: {path}")
    stat = path.stat()
    if stat.st_size <= 0:
        raise DownloadError(f"Saved file is empty: {path.name}")
    digest = sha256_file(path)
    result: dict[str, Any] = {
        "bytes": stat.st_size,
        "sha256": digest,
        "verified_at": datetime.now().isoformat(timespec="seconds"),
        "mtime_ns": stat.st_mtime_ns,
    }
    extension = path.suffix.casefold()
    if extension in VIDEO_EXTENSIONS:
        result.update(probe_video(path, ffprobe))
        result["content_hash"] = _video_content_hash(path, ffmpeg, digest)
    elif extension in IMAGE_EXTENSIONS:
        try:
            from PIL import Image
            with Image.open(path) as image:
                image.verify()
            with Image.open(path) as image:
                result["width"], result["height"] = image.size
        except Exception as exc:
            raise DownloadError(f"Pillow could not verify {path.name}: {exc}") from exc
        result["content_hash"] = "sha256:" + digest
        if extension != ".gif":
            hashes = image_visual_hashes(path)
            result["visual_hashes"] = hashes
            result["visual_hashes_json"] = json.dumps(hashes, sort_keys=True)
    else:
        raise DownloadError(f"Unsupported saved media type: {path.name}")
    return result


def _duplicate_default(ledger: DownloadDatabase, candidates: list[dict]) -> int:
    ranked = []
    for index, item in enumerate(candidates):
        preference = ledger.category_preference(str(item.get("category") or ""))
        area = int(item.get("width") or 0) * int(item.get("height") or 0)
        ranked.append(((preference, area, int(item.get("bytes") or 0), -index), index))
    return max(ranked)[1]


def duplicate_alert_beep() -> None:
    """Play three very short ascending tones when unattended input is needed."""
    if os.name != "nt":
        print("\a", end="", flush=True)
        return
    try:
        import winsound
        for frequency in (880, 1175, 1568):
            winsound.Beep(frequency, 45)
    except (ImportError, RuntimeError):
        print("\a", end="", flush=True)


def choose_duplicate_keep(candidates: list[dict], default_index: int, controls: RunControls | None = None,
                          input_fn=input, *, heading: str = "Exact duplicate content found") -> int | None:
    """Choose an exact-duplicate file with arrows; Enter accepts the learned default."""
    if len(candidates) < 2:
        return 0 if candidates else None
    full_indexes = [index for index, item in enumerate(candidates)
                    if re.search(r"\bfull\b", Path(item["path"]).stem, re.I)]
    part_indexes = [index for index, item in enumerate(candidates)
                    if re.search(r"\bpart\s*\d*\b", Path(item["path"]).stem, re.I)]
    if len(full_indexes) == 1 and part_indexes and len(full_indexes) + len(part_indexes) == len(candidates):
        selected = full_indexes[0]
        print(terminal_text(f"♻️ Duplicate labels differ only by Part/Full; automatically keeping Full: "
                            f"{Path(candidates[selected]['path']).name}"))
        return selected
    alert_width = 62
    alert_lines = [
        "╔" + "═" * alert_width + "╗",
        "║" + "💥 DUPLICATE FOUND! 💥".center(alert_width) + "║",
        "╚" + "═" * alert_width + "╝",
    ]
    alert = "\n" + "\n".join(
        f"\x1b[5;30;103m{line}\x1b[0m" for line in alert_lines
    )
    duplicate_alert_beep()
    print(alert)
    print(terminal_text(f"♻️ {heading}. Choose the copy to keep:"))
    interactive = getattr(sys.stdin, "isatty", lambda: False)()
    if not interactive and input_fn is input:
        print("Non-interactive run: preserving every copy.")
        return None
    guard = controls.suspend_input() if controls else nullcontext()
    with guard:
        if os.name == "nt" and interactive and input_fn is input:
            import msvcrt
            selected = default_index
            first = True
            deadline = time.monotonic() + 600
            while True:
                if time.monotonic() >= deadline:
                    print(terminal_text("\n⏱️ Duplicate prompt timed out after 10 minutes; keeping the default."))
                    return default_index
                if not first:
                    sys.stdout.write(f"\x1b[{len(candidates)}A")
                first = False
                for index, item in enumerate(candidates):
                    pointer = "▶" if index == selected else " "
                    default = " (learned default)" if index == default_index else ""
                    category = f" [{item.get('category')}]" if item.get("category") else ""
                    sys.stdout.write(terminal_text(
                        f"\r\x1b[2K {pointer} {Path(item['path']).name}{category}{default}\n"
                    ))
                sys.stdout.flush()
                if not msvcrt.kbhit():
                    time.sleep(0.05)
                    continue
                key = msvcrt.getwch()
                if key in ("\r", "\n"):
                    return selected
                if key in ("\x00", "\xe0"):
                    arrow = msvcrt.getwch()
                    if arrow == "H":
                        selected = (selected - 1) % len(candidates)
                    elif arrow == "P":
                        selected = (selected + 1) % len(candidates)
                elif key == "\x1b":
                    return None
        for index, item in enumerate(candidates, 1):
            default = " [default]" if index - 1 == default_index else ""
            print(f"  [{index}] {item['path']}{default}")
        try:
            answer = input_fn(f"Keep which file? [Enter={default_index + 1}; 0=keep all]: ").strip()
        except EOFError:
            return None
        if not answer:
            return default_index
        if answer.isdigit() and 1 <= int(answer) <= len(candidates):
            return int(answer) - 1
        return None


def resolve_exact_duplicates(ledger: DownloadDatabase, saved: dict, panel,
                             controls: RunControls | None = None) -> dict:
    content_hash = str(saved.get("content_hash") or "")
    if not content_hash:
        return saved
    candidates = ledger.duplicate_candidates(content_hash)
    if len(candidates) < 2:
        return saved
    selected = choose_duplicate_keep(candidates, _duplicate_default(ledger, candidates), controls)
    if selected is None:
        panel.log("♻️ Exact duplicates preserved; no copy was selected for recycling.")
        return saved
    try:
        from send2trash import send2trash
    except ImportError as exc:
        raise DownloadError("Duplicate cleanup requires send2trash so deletion is always recoverable.") from exc
    keep = candidates[selected]
    discarded = []
    for index, item in enumerate(candidates):
        if index == selected:
            continue
        path = Path(item["path"])
        try:
            send2trash(str(path))
        except Exception as exc:
            panel.log(f"⚠️ Duplicate retained because Recycle Bin failed: {path}: {exc}")
            continue
        ledger.relink_duplicate_path(content_hash, item["path"], keep["path"])
        discarded.append(item)
        panel.log(f"♻️ Recycled exact duplicate: {path.name}; kept {Path(keep['path']).name}")
    if discarded:
        ledger.record_duplicate_choice(content_hash, keep, discarded)
    result = dict(saved)
    result["path"] = keep["path"]
    result["bytes"] = keep.get("bytes") or Path(keep["path"]).stat().st_size
    return result


def resolve_clip_image_variants(ledger: DownloadDatabase, output: Path, clip: Clip, panel,
                                controls: RunControls | None = None) -> list[str]:
    """Offer crop-aware same-clip image groups immediately after verification."""
    def progress(done, total):
        if hasattr(panel, "draw_status"):
            panel.draw_status(f"🖼️ Scanning still images for variants: {done}/{total}")

    groups = studio_image_variant_plan(ledger, output, clip, panel)
    panel.log(f"🖼️ Image-variant scan complete: {len(groups)} candidate group(s) found.")
    recycled: list[str] = []
    for group in groups:
        candidates = [group["keep"], *group["recycle"]]
        selected = choose_duplicate_keep(
            candidates, 0, controls,
            heading=f"Same image detected by {group.get('matched_by', 'visual comparison')}",
        )
        if selected is None:
            panel.log("♻️ Similar image variants preserved; no copy was selected for recycling.")
            continue
        try:
            from send2trash import send2trash
        except ImportError as exc:
            raise DownloadError("Image-variant cleanup requires send2trash so deletion is always recoverable.") from exc
        keep = candidates[selected]
        for index, item in enumerate(candidates):
            if index == selected:
                continue
            path = Path(item["path"])
            try:
                send2trash(str(path))
                ledger.mark_media_recycled(item)
                recycled.append(str(path))
                panel.log(f"♻️ Recycled lower-priority same-image variant: {path.name}; "
                          f"kept {Path(keep['path']).name}")
            except Exception as exc:
                panel.log(f"⚠️ Similar image retained because Recycle Bin failed: {path}: {exc}")
    return recycled


def studio_image_variant_plan(ledger, output: Path, clip: Clip, panel) -> list[dict]:
    """Match current stills against the studio's cached fingerprints, without file scans."""
    rows = [dict(row) for row in ledger.connection.execute(
        "SELECT * FROM media WHERE studio_id=? AND status='success' AND path IS NOT NULL "
        "AND (role='thumbnail' OR role='image' OR role LIKE 'image-%')",
        (clip.studio_id,))]
    threshold = int(load_config().get('image_similarity_hamming', DEFAULT_IMAGE_HASH_DISTANCE))
    # A distance <= k guarantees at least one of k+1 disjoint bit slices
    # matches exactly. These buckets shortlist candidates without losing
    # matches; the full crop-aware comparison below makes the final decision.
    buckets = {}
    decoded = {}
    for index, row in enumerate(rows):
        try:
            hashes = json.loads(row.get('visual_hashes') or '{}')
        except (ValueError, TypeError):
            hashes = {}
        decoded[index] = hashes
        for label, value in hashes.items():
            try:
                bits, number = len(value) * 4, int(value, 16)
            except (ValueError, TypeError):
                continue
            for part in range(min(threshold + 1, bits)):
                divisions = min(threshold + 1, bits)
                start, end = bits * part // divisions, bits * (part + 1) // divisions
                key = (label.split('@')[0], bits, part, (number >> start) & ((1 << (end-start))-1))
                buckets.setdefault(key, set()).add(index)
    plans, seen = [], set()
    targets = [i for i, row in enumerate(rows) if str(row['clip_id']) == str(clip.id)]
    for done, index in enumerate(targets, 1):
        row = rows[index]
        nearby = set()
        for label, value in decoded[index].items():
            bits, number = len(value)*4, int(value, 16)
            divisions = min(threshold+1, bits)
            for part in range(divisions):
                start, end = bits*part//divisions, bits*(part+1)//divisions
                nearby.update(buckets.get((label.split('@')[0], bits, part,
                    (number >> start) & ((1 << (end-start))-1)), ()))
        family = _still_image_family(Media(row['url'], row['role']))
        nearby.update(i for i, other in enumerate(rows)
                      if _still_image_family(Media(other['url'], other['role'])) == family)
        for other_index in nearby - {index}:
            pair = tuple(sorted((index, other_index)))
            if pair in seen:
                continue
            seen.add(pair)
            other = rows[other_index]
            distance = visual_hash_distance(decoded[index], decoded[other_index])
            if (_still_image_family(Media(other['url'], other['role'])) != family
                    and (distance is None or distance > threshold)):
                continue
            candidates = [dict(row), dict(other)]
            candidates = [item for item in candidates if Path(item['path']).parent.resolve() == output.resolve()
                          and Path(item['path']).is_file()]
            if len(candidates) != 2 or candidates[0]['path'] == candidates[1]['path']:
                continue
            candidates.sort(key=lambda item: (int(item.get('width') or 0)*int(item.get('height') or 0),
                                               int(item.get('bytes') or 0)), reverse=True)
            plans.append({'keep': candidates[0], 'recycle': candidates[1:],
                          'matched_by': 'studio fingerprint index'})
        if hasattr(panel, 'transfer_progress'):
            panel.transfer_progress(done, len(targets), '🖼️ Studio image fingerprint lookup')
    return plans


def file_extension(url: str, content_type: str) -> str:
    mime = content_type.split(";", 1)[0].strip().lower()
    types = {"video/mp4": ".mp4", "video/webm": ".webm", "video/quicktime": ".mov",
             "video/x-ms-wmv": ".wmv", "video/ogg": ".ogv", "image/jpeg": ".jpg",
             "image/gif": ".gif", "image/png": ".png", "image/webp": ".webp", "image/avif": ".avif"}
    if mime in types:
        return types[mime]
    ext = Path(unquote(urlsplit(url).path)).suffix.lower()
    if mime in ("application/octet-stream", "binary/octet-stream", "") and ext in VIDEO_EXTENSIONS | IMAGE_EXTENSIONS:
        return ".jpg" if ext == ".jpeg" else ext
    raise DownloadError(f"Expected media, received {mime or 'unknown content type'}")


def tag_video_partial(partial: Path, extension: str, category: str, ffmpeg: str, ffprobe: str) -> Path:
    """Stream-copy to a new staged file; never edit existing video bytes in place."""
    formats = {".mp4": "mp4", ".m4v": "mp4", ".mov": "mov", ".webm": "webm",
               ".wmv": "asf", ".avi": "avi", ".ogv": "ogg"}
    tagged = collision_path(partial.with_name(partial.name + f".tag-{uuid.uuid4().hex[:8]}.part"))
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
               "-i", str(partial), "-map", "0", "-map_metadata", "0", "-c", "copy",
               "-metadata", f"genre={category}", "-metadata:s", f"genre={category}",
               "-f", formats[extension], str(tagged)]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                            errors="replace", timeout=120, check=False)
    if result.returncode:
        raise DownloadError(f"Category metadata could not be written; staging files preserved: {result.stderr.strip()}")
    check = subprocess.run([ffprobe, "-v", "error", "-show_entries",
                            "format_tags=genre:stream_tags=genre", "-of", "json", str(tagged)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=60, check=False)
    try:
        tags = json.loads(check.stdout)
        genres = [value for obj in dicts(tags) for key, value in obj.items() if key.casefold() == "genre"]
    except (json.JSONDecodeError, TypeError):
        genres = []
    if check.returncode or category not in genres:
        raise DownloadError("Category metadata verification failed; untagged and tagged staging files preserved.")
    return tagged


def download_media(session, media: Media, output: Path, stem: str, referer: str,
                   panel: ProgressPanel, *, video_category: str = "", ffmpeg: str = "ffmpeg",
                   ffprobe: str = "ffprobe", pacer: DownloadPacer | None = None) -> Path:
    """Try the best still first, falling back only when its URL is gone."""
    candidates = (media.url, *media.alternate_urls)
    for index, url in enumerate(candidates):
        candidate = Media(url, media.role)
        try:
            return _download_media_one(session, candidate, output, stem, referer, panel,
                                       video_category=video_category, ffmpeg=ffmpeg, ffprobe=ffprobe,
                                       pacer=pacer)
        except Exception as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if status not in (404, 410) or index + 1 >= len(candidates):
                raise
            panel.log(f"↪️ {media.role} candidate returned HTTP {status}; trying fallback URL "
                      f"({index + 2}/{len(candidates)}): {candidates[index + 1]}")
    raise DownloadError(f"No available media candidate for {stem}")


def _download_media_one(session, media: Media, output: Path, stem: str, referer: str,
                        panel: ProgressPanel, *, video_category: str = "", ffmpeg: str = "ffmpeg",
                        ffprobe: str = "ffprobe", pacer: DownloadPacer | None = None,
                        fresh_after_416: bool = False) -> Path:
    # Stream in bounded chunks. Exclusive file creation prevents overwrite races.
    hinted_ext = Path(unquote(urlsplit(media.url).path)).suffix.lower()
    if hinted_ext == ".jpeg":
        hinted_ext = ".jpg"
    hinted_partial = (output / (stem + hinted_ext)).with_name(
        (output / (stem + hinted_ext)).name + ".part"
    ) if hinted_ext else None
    resume_from = hinted_partial.stat().st_size if not fresh_after_416 and hinted_partial and hinted_partial.is_file() else 0
    headers = {"Referer": referer}
    if resume_from:
        headers["Range"] = f"bytes={resume_from}-"
    if pacer is not None:
        pacer.shared_turn("media request")
    with session.get(media.url, headers=headers, stream=True, timeout=(20, 60)) as response:
        if response.status_code == 416 and resume_from:
            panel.log(f"🔁 HTTP 416 for a {resume_from:,}-byte partial; preserving it and retrying the full file.")
            return _download_media_one(session, media, output, stem, referer, panel,
                                       video_category=video_category, ffmpeg=ffmpeg, ffprobe=ffprobe,
                                       pacer=pacer, fresh_after_416=True)
        if response.status_code in (401, 403, 429):
            raise SiteBlocked(f"Media returned HTTP {response.status_code}; stopping this run.")
        response.raise_for_status()
        if response.status_code == 206 and not resume_from:
            raise DownloadError("Server returned partial media to a full-file request.")
        ext = file_extension(response.url, response.headers.get("Content-Type", ""))
        target = collision_path(output / (stem + ext))
        partial = target.with_name(target.name + ".part")
        if fresh_after_416:
            partial = collision_path(partial)
        if response.status_code == 206:
            content_range = response.headers.get("Content-Range", "")
            match = re.match(r"bytes\s+(\d+)-\d+/(\d+|\*)", content_range, re.I)
            if match and int(match.group(1)) != resume_from:
                raise DownloadError("Server resumed the media at an unexpected byte offset.")
        elif resume_from:
            # The server ignored Range. Preserve the old partial and start a
            # new one rather than overwriting evidence from the interruption.
            partial = collision_path(partial)
            resume_from = 0
        content_range = response.headers.get("Content-Range", "")
        range_match = re.match(r"bytes\s+\d+-\d+/(\d+)", content_range, re.I)
        total = int(response.headers.get("Content-Length") or 0)
        expected_total = (int(range_match.group(1)) if range_match else resume_from + total
                          if response.status_code == 206 else total)
        written = resume_from
        if hasattr(panel, "transfer_progress"):
            panel.transfer_progress(written, expected_total, f"📥 {stem + ext}")
        else:
            panel.status = f"Downloading {written / 1048576:.1f} MB"
            panel.draw()
        heartbeat_stop = threading.Event()
        transfer_started = time.monotonic()
        last_chunk_at = transfer_started

        def transfer_heartbeat():
            while not heartbeat_stop.wait(15.0):
                quiet_for = int(time.monotonic() - last_chunk_at)
                elapsed = int(time.monotonic() - transfer_started)
                panel.log(f"⏳ Media transfer still active: {stem + ext}; "
                          f"{written / 1048576:.1f} MB received; "
                          f"no new data for {quiet_for}s (elapsed {elapsed}s)")

        heartbeat = threading.Thread(target=transfer_heartbeat,
                                     name="c4sdl-transfer-heartbeat", daemon=True)
        heartbeat.start()
        try:
            with partial.open("ab" if resume_from else "xb") as stream:
                for chunk in response.iter_content(256 * 1024):
                    if chunk:
                        stream.write(chunk)
                        written += len(chunk)
                        last_chunk_at = time.monotonic()
                        if hasattr(panel, "transfer_progress"):
                            panel.transfer_progress(written, expected_total, f"📥 {stem + ext}")
                        else:
                            panel.status = f"Downloading {written / 1048576:.1f} MB"
                            panel.draw()
                stream.flush()
                os.fsync(stream.fileno())
            if written == 0 or (expected_total and not response.headers.get("Content-Encoding") and written != expected_total):
                raise DownloadError("Incomplete media response; partial file preserved.")
            publish = partial
            if video_category and ext in VIDEO_EXTENSIONS:
                panel.log(f"🏷️ Embedding primary category: {video_category}")
                publish = tag_video_partial(partial, ext, video_category, ffmpeg, ffprobe)
            # Windows rename does not replace existing files; hard-link publication is
            # atomic and refuses collisions on other platforms. No existing file is removed.
            while True:
                target = collision_path(output / (stem + ext))
                try:
                    if os.name == "nt":
                        publish.rename(target)
                    else:
                        os.link(publish, target)
                        from send2trash import send2trash
                        send2trash(str(publish))
                    break
                except FileExistsError:
                    continue
            if publish != partial:
                try:
                    from send2trash import send2trash
                    send2trash(str(partial))
                except Exception as exc:
                    # A successful tagged download remains successful if the
                    # Recycle Bin is unavailable. Never permanently delete.
                    panel.log(f"⚠️ Kept untagged staging file (could not recycle): {partial}: {exc}")
                else:
                    panel.log(f"♻️ Recycled untagged staging file: {partial}; recoverable from Recycle Bin.")
            return target
        except BaseException:
            if partial.exists():
                panel.log(f"Preserved incomplete file: {partial}")
            raise
        finally:
            heartbeat_stop.set()
            heartbeat.join(timeout=1)


def base_name(output: Path, studio: str, category: str, clip: Clip,
              *, include_category_prefix: bool = False) -> str:
    category_tag = category_prefix(category) if include_category_prefix else ""
    prefix = " - ".join(x for x in (category_tag, studio, category, clean_title(clip.title)) if x)
    stem = safe_filename(prefix)
    # Leave room for suffixes and .part on Windows systems without long paths enabled.
    room = min(190, 240 - len(str(output)) - 40)
    if room < 30:
        raise DownloadError("Destination path is too long; choose a shorter folder.")
    if len(stem) > room:
        stem = stem[:room - len(clip.id) - 3].rstrip(" .") + f" [{clip.id}]"
    return stem


def media_stem(stem: str, role: str) -> str:
    """Use singular, predictable names for the reduced media set."""
    return stem if role == "preview" else f"{stem}-{role}"


def clone_browser_profile(source: Path, destination: Path, status=None):
    """Copy only login state, with bounded SQLite snapshots and visible progress.

    The destination must be new. Failed snapshots stay as uniquely named
    partials, never as a seemingly complete Cookies database. No login values
    are logged, and the source browser can remain open throughout the copy.
    """
    source = source.resolve()
    destination = destination.resolve()
    if not source.is_dir():
        raise DownloadError(
            f"Could not clone browser profile: source profile is not available at {source}. "
            "The first run must finish creating its logged-in profile before another run can share it."
        )
    if destination == source or source in destination.parents:
        raise DownloadError("The concurrent profile must be outside the source profile.")
    destination.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    copied = 0
    last_update = 0.0

    def update(path: Path, detail: str = "", force: bool = False):
        nonlocal last_update
        now = time.monotonic()
        relative = path.relative_to(source)
        if now - started >= PROFILE_CLONE_TIMEOUT_SECONDS:
            raise DownloadError(f"Login-state copy exceeded {PROFILE_CLONE_TIMEOUT_SECONDS:g}s at {relative}. "
                                f"Source: {source}. Incomplete copy preserved at {destination}.")
        if force or now - last_update >= 0.5:
            message = (f"🔐 Copying login state: {relative} | {copied} files, {now - started:.1f}s"
                       + (f" | {detail}" if detail else ""))
            if status:
                status(message)
            else:
                print(terminal_text(message), file=sys.stderr, flush=True)
            last_update = now

    def is_sqlite_database(path: Path) -> bool:
        try:
            with path.open("rb") as stream:
                return stream.read(16) == b"SQLite format 3\x00"
        except OSError:
            return False

    def snapshot_sqlite(src: Path, dst: Path):
        # SQLite's backup API captures a transactionally consistent image even
        # while Chrome has the source database open. Copying DB/WAL separately
        # can otherwise miss the newest login-cookie updates.
        source_uri = src.resolve().as_uri() + "?mode=ro"
        source_db = target_db = None
        snapshot_started = time.monotonic()

        def progress(code, remaining, total):
            update(src, "database busy; waiting" if code in (5, 6) else f"{total - remaining}/{total} pages")
            if time.monotonic() - snapshot_started >= PROFILE_DATABASE_TIMEOUT_SECONDS:
                raise TimeoutError(f"SQLite login snapshot remained busy for {PROFILE_DATABASE_TIMEOUT_SECONDS:g}s")

        try:
            # busy_timeout does not bound Python's backup retry loop. Its
            # progress callback must enforce a deadline even on SQLITE_BUSY.
            source_db = sqlite3.connect(source_uri, uri=True, timeout=0)
            source_db.execute("PRAGMA busy_timeout=0")
            target_db = sqlite3.connect(str(dst), timeout=0)
            source_db.backup(target_db, pages=128, progress=progress, sleep=0.05)
        finally:
            if target_db is not None:
                target_db.close()
            if source_db is not None:
                source_db.close()

    def ignore(_directory: str, names: list[str]) -> set[str]:
        ignored = set()
        for name in names:
            folded = name.casefold()
            if (name in PROFILE_COPY_IGNORES or "singleton" in folded
                    or folded.endswith(PROFILE_SQLITE_SIDECARS)
                    or folded.endswith(".lock")):
                ignored.add(name)
        return ignored

    def copy_file(src: Path, dst: Path):
        nonlocal copied
        update(src, force=True)
        dst.parent.mkdir(parents=True, exist_ok=True)
        last_error = None
        for attempt in range(3):
            partial = dst.with_name(dst.name + f".copy-{uuid.uuid4().hex}.part")
            try:
                if is_sqlite_database(src):
                    snapshot_sqlite(src, partial)
                else:
                    with src.open("rb") as reader, partial.open("xb") as writer:
                        while chunk := reader.read(1024 * 1024):
                            writer.write(chunk)
                            update(src)
                # Publish only a completed snapshot/copy. Preserve every old
                # file if an unexpected destination collision occurs.
                if dst.exists():
                    raise DownloadError(f"Profile copy refuses to replace existing file: {dst}")
                partial.rename(dst)
                copied += 1
                return
            except TimeoutError as exc:
                last_error = exc
                break
            except (OSError, sqlite3.Error) as exc:
                last_error = exc
                if attempt < 2:
                    update(src, f"retry {attempt + 1}/2: {exc}", force=True)
                    time.sleep(0.15 * (attempt + 1))
        raise DownloadError(f"Could not copy login state {src.relative_to(source)}: {last_error}. "
                            f"Source: {source}. Incomplete copy preserved at {destination}. "
                            "Close the source browser briefly if this login file remains locked.") from last_error

    def copy_directory(src: Path, dst: Path):
        update(src)
        dst.mkdir(parents=True, exist_ok=True)
        with os.scandir(src) as scan:
            entries = sorted(scan, key=lambda entry: entry.name)
        ignored = ignore(str(src), [entry.name for entry in entries])
        for entry in entries:
            if entry.name in ignored:
                continue
            child_src, child_dst = Path(entry.path), dst / entry.name
            if entry.is_dir(follow_symlinks=False):
                copy_directory(child_src, child_dst)
            elif entry.is_file(follow_symlinks=False):
                copy_file(child_src, child_dst)

    def copy_selected(src: Path):
        relative = src.relative_to(source)
        if any((source / Path(*relative.parts[:index])).is_symlink()
               for index in range(1, len(relative.parts) + 1)):
            raise DownloadError(f"Login-state copy will not follow a profile symlink: {relative}")
        dst = destination / relative
        if src.is_dir():
            copy_directory(src, dst)
        elif src.is_file():
            copy_file(src, dst)

    copy_selected(source / "Local State")
    with os.scandir(source) as scan:
        profiles = sorted(entry.name for entry in scan if entry.is_dir(follow_symlinks=False)
                          and (entry.name == "Default" or re.fullmatch(r"Profile \d+", entry.name)))
    for profile in profiles:
        for relative in PROFILE_LOGIN_PATHS:
            copy_selected(source / profile / relative)
    write_new_json(destination / PROFILE_SNAPSHOT_MARKER,
                   {"source": str(source), "completed": datetime.now().isoformat(), "files": copied})
    message = f"✅ Login-state copy ready: {copied} files in {time.monotonic() - started:.1f}s"
    if status:
        status(message)
    else:
        print(terminal_text(message), file=sys.stderr, flush=True)


def has_login_profile(profile: Path) -> bool:
    """Recognize a saved login candidate without inspecting cookie values."""
    try:
        if not (profile / "Local State").is_file():
            return False
        return any(cookie.is_file() and cookie.stat().st_size > 0
                   for directory in profile.iterdir()
                   if directory.is_dir() and (directory.name == "Default"
                                               or re.fullmatch(r"Profile \d+", directory.name))
                   for cookie in (directory / "Network" / "Cookies", directory / "Cookies"))
    except OSError:
        return False


def migrate_legacy_login_profile(profile: Path, status) -> bool:
    """Move a usable temporary-profile login into AppData on first v0.9 use."""
    try:
        if profile.resolve() != DEFAULT_PROFILE_DIR.resolve() or profile.exists() \
                or not has_login_profile(LEGACY_DEFAULT_PROFILE_DIR):
            return False
        profile.parent.mkdir(parents=True, exist_ok=True)
        staging = profile.parent / f".{profile.name}-migration-{uuid.uuid4().hex[:10]}"
        status(f"🔐 Moving the saved login from temporary storage into AppData: {profile}")
        clone_browser_profile(LEGACY_DEFAULT_PROFILE_DIR, staging, status=status)
        try:
            staging.rename(profile)
        except FileExistsError:
            # A concurrent process won the migration race. Preserve this valid
            # copy as an idle snapshot rather than deleting or overwriting it.
            snapshot_root = profile.parent / PROFILE_SNAPSHOT_ROOT
            snapshot_root.mkdir(parents=True, exist_ok=True)
            staging.rename(collision_path(snapshot_root / staging.name))
        status(f"✅ Persistent AppData login is ready: {profile}")
        return True
    except (DownloadError, OSError) as exc:
        status(f"⚠️ The old temporary login could not be migrated: {exc}")
        return False


def saved_login_candidates(profile: Path) -> list[Path]:
    """Prefer completed, never-opened snapshots; allow old idle run profiles."""
    candidates = []
    for folder in (PROFILE_SNAPSHOT_ROOT, PROFILE_FALLBACK_ROOT):
        root = profile.parent / folder
        if not root.is_dir():
            continue
        directories = sorted((item for item in root.iterdir() if item.is_dir()),
                             key=lambda item: item.stat().st_mtime, reverse=True)
        for item in directories:
            if folder == PROFILE_SNAPSHOT_ROOT and not (item / PROFILE_SNAPSHOT_MARKER).is_file():
                continue
            owner = re.match(r"run-(\d+)-", item.name)
            if owner and DownloadDatabase._pid_alive(int(owner[1])):
                continue
            if has_login_profile(item):
                candidates.append(item)
    return candidates[:3]


def write_profile_run_marker(profile: Path, args) -> None:
    """Link a disposable concurrent profile to its durable job-history row."""
    marker = {
        "run_id": getattr(args, "_history_run_id", None),
        "scope_key": getattr(args, "_history_scope_key", None),
        "owner_pid": os.getpid(),
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "version": VERSION,
    }
    try:
        atomic_json_write(profile / PROFILE_RUN_MARKER, marker)
    except OSError:
        # The 21-day fallback can still reclaim an unmarked profile. A marker
        # failure must not prevent the actual download from starting.
        pass


def _profile_creation_time(profile: Path, marker: dict, fallback: datetime) -> datetime:
    try:
        created = marker.get("created_at") if isinstance(marker, dict) else None
        if created:
            return datetime.fromisoformat(str(created))
    except (TypeError, ValueError):
        pass
    try:
        return datetime.fromtimestamp(profile.stat().st_mtime)
    except OSError:
        return fallback


def _process_uses_browser_profile(profile: Path) -> bool | None:
    """Return whether a live process names this user-data-dir, if inspectable."""
    try:
        import psutil
    except ImportError:
        return None
    try:
        wanted = os.path.normcase(str(profile.resolve()))
    except OSError:
        wanted = os.path.normcase(str(profile.absolute()))
    inspected = False
    for process in psutil.process_iter(("cmdline",)):
        try:
            command = process.info.get("cmdline") or []
            inspected = True
        except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
            continue
        for index, argument in enumerate(command):
            value = None
            if str(argument).startswith("--user-data-dir="):
                value = str(argument).split("=", 1)[1]
            elif argument == "--user-data-dir" and index + 1 < len(command):
                value = str(command[index + 1])
            if value:
                try:
                    actual = os.path.normcase(str(Path(value).expanduser().resolve()))
                except OSError:
                    actual = os.path.normcase(str(Path(value).expanduser().absolute()))
                if actual == wanted:
                    return True
    return False if inspected else None


def _completed_profile_run_ids(database_path: Path) -> set[str]:
    if not database_path.is_file():
        return set()
    connection = None
    try:
        connection = sqlite3.connect(database_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
        placeholders = ",".join("?" for _ in PROFILE_CLEANUP_COMPLETE_STATUSES)
        rows = connection.execute(
            f"SELECT run_id FROM run_history WHERE status IN ({placeholders})",
            tuple(PROFILE_CLEANUP_COMPLETE_STATUSES),
        )
        return {str(row[0]) for row in rows}
    except (OSError, sqlite3.Error):
        return set()
    finally:
        if connection is not None:
            connection.close()


def cleanup_browser_profile_runs(config: dict, *, force: bool = False,
                                 now: datetime | None = None,
                                 root: Path | None = None,
                                 database_path: Path | None = None,
                                 state_path: Path | None = None,
                                 process_uses_profile=None,
                                 recycle=None,
                                 status=None) -> dict:
    """Periodically recycle inactive completed or three-week-old run profiles.

    Only direct child directories of ``.browser-profile-runs`` are eligible.
    Live downloader PIDs and browser processes using a candidate profile always
    win over age/history. If process inspection is unavailable, Chromium lock
    markers conservatively protect the folder.
    """
    settings = (config.get("browser_profile_cleanup") or {}) if isinstance(config, dict) else {}
    if not settings.get("enabled", True) and not force:
        return {"ran": False, "recycled": [], "retained": [], "reason": "disabled"}
    now = now or datetime.now()
    interval = max(1.0, float(settings.get("interval_hours", 24)))
    maximum_age = max(1.0, float(settings.get("maximum_age_days", 21)))
    root = Path(root or (DEFAULT_PROFILE_DIR.parent / PROFILE_FALLBACK_ROOT))
    database_path = Path(database_path or PRIVATE_DATABASE_PATH)
    state_path = Path(state_path or (APP_DATA_ROOT / PROFILE_CLEANUP_STATE))
    status = status or (lambda message: print(terminal_text(message), file=sys.stderr, flush=True))
    if not force and state_path.is_file():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
            last = datetime.fromisoformat(str(state.get("finished_at")))
            if now - last < timedelta(hours=interval):
                return {"ran": False, "recycled": [], "retained": [], "reason": "not-due"}
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            pass
    if not root.is_dir():
        return {"ran": False, "recycled": [], "retained": [], "reason": "no-run-folder"}

    coordinator = acquire_profile_lease(root / "cleanup-coordinator")
    if coordinator is None:
        return {"ran": False, "recycled": [], "retained": [], "reason": "another-cleanup-running"}
    recycled: list[str] = []
    retained: list[dict] = []
    errors: list[str] = []
    try:
        completed_ids = _completed_profile_run_ids(database_path)
        process_check = process_uses_profile or _process_uses_browser_profile
        if recycle is None:
            try:
                from send2trash import send2trash
            except ImportError as exc:
                raise DownloadError(
                    "Browser-profile housekeeping requires send2trash; no profile was deleted."
                ) from exc
            recycle = send2trash
        root_resolved = root.resolve()
        candidates = sorted((item for item in root.iterdir() if item.is_dir()),
                            key=lambda item: item.stat().st_mtime)
        if candidates:
            status(f"🧹 v{VERSION}: checking {len(candidates)} disposable browser-run profile(s)...")
        for profile in candidates:
            # Never follow a junction/symlink or accept anything except a direct
            # child of the exact housekeeping root.
            try:
                profile_resolved = profile.resolve()
            except OSError:
                profile_resolved = profile
            if profile.is_symlink() or profile_resolved.parent != root_resolved:
                retained.append({"name": profile.name, "reason": "unsafe-path"})
                continue
            marker = {}
            try:
                marker_path = profile / PROFILE_RUN_MARKER
                if marker_path.is_file():
                    marker = json.loads(marker_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                marker = {}
            owner = re.match(r"run-(\d+)-", profile.name)
            if owner and DownloadDatabase._pid_alive(int(owner.group(1))):
                retained.append({"name": profile.name, "reason": "downloader-running"})
                continue
            browser_active = process_check(profile)
            has_lock_marker = any(os.path.lexists(str(profile / name)) for name in PROFILE_LOCK_NAMES)
            if browser_active is True or (browser_active is None and has_lock_marker):
                retained.append({"name": profile.name, "reason": "browser-running"})
                continue
            created = _profile_creation_time(profile, marker, now)
            old = now - created >= timedelta(days=maximum_age)
            completed = bool(marker.get("run_id") and str(marker["run_id"]) in completed_ids)
            if not (old or completed):
                retained.append({"name": profile.name, "reason": "recent-incomplete"})
                continue
            reason = "completed job" if completed else f"at least {maximum_age:g} days old"
            try:
                recycle(str(profile))
                recycled.append(profile.name)
                status(f"♻️ Recycled inactive browser profile {profile.name} ({reason}).")
            except Exception as exc:
                errors.append(f"{profile}: {exc}")
                status(f"⚠️ Kept browser profile {profile.name}; Recycle Bin failed: {exc}")
        result = {
            "ran": True, "finished_at": now.isoformat(timespec="seconds"),
            "maximum_age_days": maximum_age, "recycled": recycled,
            "retained": retained, "errors": errors,
        }
        state_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_json_write(state_path, result)
        if candidates:
            status(f"✅ Browser-profile housekeeping finished: {len(recycled)} recycled, "
                   f"{len(retained)} retained, {len(errors)} errors.")
        return result
    finally:
        release_profile_lease(coordinator)


def clone_concurrent_profile(profile: Path, destination: Path, status) -> Path:
    """Use a saved login when the retained browser exclusively locks Cookies."""
    errors = []
    candidates = [profile, *saved_login_candidates(profile)]
    for index, source in enumerate(candidates):
        target = collision_path(destination)
        if index:
            status(f"🔐 Trying saved login from {source.name}; the shared profile is busy")
        try:
            clone_browser_profile(source, target, status=status)
            return target
        except (DownloadError, OSError) as exc:
            errors.append(f"{source}: {exc}")
            status(f"⚠️ Login copy unavailable: {exc}")
    raise DownloadError("No readable login profile was available. " + " | ".join(errors)
                        + " Close the retained downloader browser once, then retry; "
                        "future runs keep an idle login snapshot for concurrent startup.")


def preserve_login_snapshot(profile: Path, source: Path, status):
    """Keep an encrypted on-disk cookie snapshot that Chrome never opens."""
    if not has_login_profile(source):
        return
    root = profile.parent / PROFILE_SNAPSHOT_ROOT
    snapshot = root / f"login-{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:10]}"
    try:
        status("🔐 Saving an idle login snapshot for concurrent runs")
        clone_browser_profile(source, snapshot, status=status)
    except (DownloadError, OSError) as exc:
        # An available run profile may still be used; retaining older complete
        # snapshots is preferable to aborting a job over snapshot maintenance.
        status(f"⚠️ Could not refresh the idle login snapshot: {exc}")


def acquire_profile_lease(profile_dir: Path):
    """Atomically decide which process may launch the reusable profile.

    Chromium's own singleton lock can appear slightly after Playwright starts
    Chrome. This small OS-backed lease closes that startup race; the OS releases
    it automatically if a downloader is terminated.
    """
    lease_path = profile_dir.parent / f".{profile_dir.name}.clips4sale.lock"
    try:
        lease_path.parent.mkdir(parents=True, exist_ok=True)
        stream = lease_path.open("a+b")
    except OSError:
        return None
    try:
        stream.seek(0, os.SEEK_END)
        if stream.tell() == 0:
            stream.write(b"\0")
            stream.flush()
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return stream
    except (OSError, ImportError):
        stream.close()
        return None


def release_profile_lease(lease):
    if lease is None:
        return
    try:
        lease.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lease.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(lease.fileno(), fcntl.LOCK_UN)
    except (OSError, ImportError):
        pass
    finally:
        lease.close()


def close_browser_resources(context, browser, report: dict):
    """Close browser handles without masking the saved run report on shutdown."""
    resources = [context]
    if browser is not None and browser is not context:
        resources.append(browser)
    for resource in resources:
        if resource is None:
            continue
        try:
            resource.close()
        except Exception as exc:
            message = str(exc)
            normalized = message.casefold()
            if "connection closed while reading from the driver" not in normalized:
                report.setdefault("errors", []).append(f"Browser cleanup warning: {message}")


def browser_executable_for(args) -> Path | None:
    """Find the visible browser matching Playwright's selected channel."""
    program_files = [os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"),
                     os.environ.get("LOCALAPPDATA")]
    candidates: list[Path] = []
    if args.browser == "chrome":
        candidates.extend(Path(root) / "Google" / "Chrome" / "Application" / "chrome.exe"
                          for root in program_files if root)
    elif args.browser == "msedge":
        candidates.extend(Path(root) / "Microsoft" / "Edge" / "Application" / "msedge.exe"
                          for root in program_files if root)
    else:
        playwright_executable = getattr(args, "_playwright_chromium_executable", None)
        if playwright_executable:
            candidates.append(Path(playwright_executable))
    candidates.extend(Path(path) for path in (
        shutil.which("chrome.exe"), shutil.which("chrome"),
        shutil.which("msedge.exe"), shutil.which("msedge"),
    ) if path)
    return next((candidate for candidate in candidates if candidate.is_file()), None)


def leave_browser_open(args, last_url: str, report: dict, panel) -> None:
    """Hand a headed persistent profile back to an ordinary visible browser.

    Playwright owns the browser it starts and necessarily closes it as its
    context shuts down.  Start a normal browser only after that cleanup has
    released the profile lock, so the user keeps a usable, logged-in window.
    """
    if getattr(args, '_shared_browser', False):
        report['browser_left_open'] = {'left_open': True, 'reason': 'shared downloader browser'}
        return
    if args.close_browser_on_exit:
        report["browser_left_open"] = {"left_open": False, "reason": "disabled by --close-browser-on-exit"}
        return
    if args.headless:
        report["browser_left_open"] = {"left_open": False, "reason": "headless run"}
        return
    if args.no_persistent_login:
        report["browser_left_open"] = {"left_open": False, "reason": "isolated non-persistent session"}
        return
    profile = getattr(args, "_profile_actual", None)
    if not profile:
        report.setdefault("errors", []).append("Browser hand-off warning: no persistent profile was available.")
        return
    executable = browser_executable_for(args)
    if executable is None:
        report.setdefault("errors", []).append("Browser hand-off warning: could not locate Chrome, Edge, or Chromium.")
        return
    target_url = last_url if str(last_url).startswith(("http://", "https://")) else args.url
    # Explicitly request a new window.  If the browser executable already has
    # an unrelated window open, its singleton handoff must not reuse or close
    # that window while returning the downloader's retained session.
    command = [str(executable), "--no-first-run", "--new-window", "--start-minimized",
               f"--user-data-dir={Path(profile)}", target_url]
    creationflags = 0
    if os.name == "nt":
        creationflags = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    try:
        # Closing a Playwright persistent context returns Chrome's singleton
        # lock asynchronously.  A short hand-off delay avoids a second window
        # briefly starting on about:blank and immediately exiting on the lock.
        time.sleep(0.5)
        protect_foreground_focus(Path(profile))
        process = subprocess.Popen(command, close_fds=True, creationflags=creationflags,
                                   startupinfo=minimized_startupinfo())
        HISTORY_ROOT.mkdir(parents=True, exist_ok=True)
        try:
            registry = json.loads(BROWSER_REGISTRY.read_text(encoding="utf-8")) if BROWSER_REGISTRY.is_file() else []
        except (OSError, json.JSONDecodeError):
            registry = []
        registry = [item for item in registry if isinstance(item, dict) and item.get("pid") != process.pid]
        registry.append({"pid": process.pid, "url": target_url, "started": datetime.now().isoformat(timespec="seconds")})
        BROWSER_REGISTRY.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        report.setdefault("errors", []).append(f"Browser hand-off warning: {exc}")
        panel.log(f"⚠️ Could not leave the browser open: {exc}")
        return
    report["browser_left_open"] = {
        "left_open": True, "profile": str(profile), "url": target_url,
        "executable": str(executable),
    }
    panel.log(f"🌐 Browser left open at: {target_url}")


def retryable_media_error(exc: Exception) -> bool:
    """Media failures remain retryable unless the user lowers ``--media-retries``."""
    return True


def session_for(context, page):
    import requests
    session = requests.Session()
    session.headers.update({"User-Agent": page.evaluate("navigator.userAgent"), "Accept-Encoding": "identity"})
    for cookie in context.cookies():
        session.cookies.set(cookie["name"], cookie["value"], domain=cookie["domain"],
                            path=cookie["path"], secure=cookie["secure"])
    return session


class SharedTabContext:
    """Expose a shared context but restrict cleanup and page reuse to our tab."""
    def __init__(self, context, page, connection):
        self.context, self.page, self.connection = context, page, connection

    @property
    def pages(self):
        return [self.page]

    def close(self):
        if not self.page.is_closed():
            self.page.close()

    def __getattr__(self, name):
        return getattr(self.context, name)


def recycle_stale_shared_marker(marker: Path, status, recycle=None) -> bool:
    """Recycle one dead shared-host record; never permanently unlink it."""
    try:
        if not marker.is_file() or marker.is_symlink():
            return False
        if recycle is None:
            from send2trash import send2trash
            recycle = send2trash
        recycle(str(marker))
        status(f"♻️ Recycled stale shared-browser record: {marker.name}")
        return True
    except Exception as exc:
        status(f"⚠️ Could not recycle stale shared-browser record {marker.name}: {exc}")
        return False


def open_shared_browser_tab(playwright, args, status):
    """Allocate one tab under a cross-process pool lock; cap each host at ten."""
    preferred = Path(args.profile_dir).expanduser().resolve() if args.profile_dir else DEFAULT_PROFILE_DIR
    pool_id = hashlib.sha256((str(preferred) + args.browser).encode()).hexdigest()[:16]
    pool = APP_DATA_ROOT / 'shared-browsers' / pool_id
    pool.mkdir(parents=True, exist_ok=True)
    progress = getattr(status, 'progress', None)

    def show_progress(current, total, label):
        if callable(progress):
            progress(current, total, label)

    lease = None
    started = time.monotonic()
    while lease is None:
        lease = acquire_profile_lease(pool / 'allocation')
        if lease is None:
            waited = time.monotonic() - started
            if waited > 120:
                raise DownloadError('Timed out waiting for shared-browser allocation.')
            if waited < 1:
                status('⏳ Another instance is allocating a browser tab; waiting up to 120s...')
            show_progress(waited, 120, f'⏳ Browser allocation lock • {math.ceil(waited)}/120s')
            time.sleep(1)
    try:
        markers = sorted(pool.glob('host-*.json'), key=lambda item: item.stat().st_mtime,
                         reverse=True)
        reuse_started = time.monotonic()
        for index, marker in enumerate(markers, 1):
            connection = None
            try:
                metadata = json.loads(marker.read_text(encoding='utf-8'))
                pid = int(metadata['pid'])
                profile = pool / str(metadata['profile'])
                if profile.is_symlink() or profile.resolve().parent != pool.resolve():
                    status(f"⚠️ Shared-browser record {index}/{len(markers)} has an unsafe profile path; skipping.")
                    recycle_stale_shared_marker(marker, status)
                    show_progress(index, len(markers),
                                  f"⚠️ Shared browser scan • skipped host {index}/{len(markers)}")
                    continue
                if not DownloadDatabase._pid_alive(pid):
                    status(f"🧹 Shared-browser host {index}/{len(markers)} is no longer running (PID {pid}).")
                    recycle_stale_shared_marker(marker, status)
                    show_progress(index, len(markers),
                                  f"🧹 Shared browser scan • stale host {index}/{len(markers)}")
                    continue
                port_file = profile / 'DevToolsActivePort'
                if not port_file.is_file():
                    status(f"⏳ Shared-browser host {index}/{len(markers)} (PID {pid}) is still starting; "
                           "trying another host.")
                    show_progress(index, len(markers),
                                  f"⏳ Shared browser scan • starting host {index}/{len(markers)}")
                    continue
                remaining_ms = int(max(0, (SHARED_BROWSER_REUSE_BUDGET_SECONDS
                                           - (time.monotonic() - reuse_started)) * 1000))
                if remaining_ms <= 0:
                    status(f"⏱️ Shared-browser reuse scan reached its "
                           f"{SHARED_BROWSER_REUSE_BUDGET_SECONDS:g}s limit; opening a fresh host.")
                    break
                status(f"🌐 Checking shared-browser host {index}/{len(markers)} (PID {pid}; "
                       f"{remaining_ms / 1000:.1f}s scan budget left)...")
                show_progress(index - 1, len(markers),
                              f"🌐 Trying shared host {index}/{len(markers)} • "
                              f"{remaining_ms / 1000:.1f}s budget")
                lines = port_file.read_text(encoding='utf-8').splitlines()
                endpoint = f'ws://127.0.0.1:{int(lines[0])}{lines[1]}'
                connection = playwright.chromium.connect_over_cdp(
                    endpoint, timeout=min(SHARED_BROWSER_CONNECT_TIMEOUT_MS, remaining_ms))
                context = connection.contexts[0]
                if len(context.pages) >= 10:
                    status(f"↩️ Shared-browser host {index}/{len(markers)} is full "
                           f"({len(context.pages)}/10 tabs).")
                    connection.close()
                    connection = None
                    show_progress(index, len(markers),
                                  f"↩️ Shared browser scan • full host {index}/{len(markers)}")
                    continue
                protect_foreground_focus(profile, browser_pid=metadata.get('pid'))
                page = context.new_page()
                status(f'🌐 v{VERSION}: joined shared downloader browser ({len(context.pages)}/10 tabs).')
                args._shared_browser = True
                return None, SharedTabContext(context, page, connection)
            except (OSError, KeyError, json.JSONDecodeError) as exc:
                status(f"⚠️ Shared-browser record {index}/{len(markers)} is invalid: {exc}")
                recycle_stale_shared_marker(marker, status)
                show_progress(index, len(markers),
                              f"⚠️ Shared browser scan • invalid host {index}/{len(markers)}")
                continue
            except Exception as exc:
                status(f"⚠️ Shared-browser host {index}/{len(markers)} did not answer: {exc}")
                show_progress(index, len(markers),
                              f"⚠️ Shared browser scan • failed host {index}/{len(markers)}")
                if connection is not None:
                    try:
                        connection.close()
                    except Exception:
                        pass
                continue
        executable = browser_executable_for(args)
        if executable is None:
            raise DownloadError('Cannot locate the selected browser for shared-tab mode.')
        profile = pool / ('profile-' + uuid.uuid4().hex)
        status('🔐 Preparing login for a new shared downloader browser...')
        if preferred.is_dir() and has_login_profile(preferred):
            profile = clone_concurrent_profile(preferred, profile, status)
        else:
            profile.mkdir()
        flags = (0x00000008 | 0x00000200) if os.name == 'nt' else 0
        command = [str(executable), '--remote-debugging-port=0',
            '--remote-debugging-address=127.0.0.1', f'--user-data-dir={profile}',
            '--no-first-run', '--no-default-browser-check', '--start-minimized', 'about:blank']
        protect_foreground_focus(profile)
        process = subprocess.Popen(command, close_fds=True, creationflags=flags,
                                   startupinfo=minimized_startupinfo())
        marker = pool / ('host-' + uuid.uuid4().hex + '.json')
        with marker.open('x', encoding='utf-8') as stream:
            json.dump({'profile': profile.name, 'pid': process.pid}, stream)
        connection = None
        for attempt in range(60):
            show_progress(attempt, 60, f'🌐 Starting fresh shared browser • {attempt}/60s')
            try:
                lines = (profile / 'DevToolsActivePort').read_text(encoding='utf-8').splitlines()
                connection = playwright.chromium.connect_over_cdp(
                    f'ws://127.0.0.1:{int(lines[0])}{lines[1]}', timeout=2000)
                break
            except Exception:
                if attempt % 5 == 0:
                    status(f'🌐 Waiting for shared browser to start ({attempt}s)...')
                    show_progress(attempt, 60, f'🌐 Starting fresh shared browser • {attempt}/60s')
                time.sleep(1)
        if connection is None:
            raise DownloadError('Shared browser did not become ready within 60 seconds.')
        context = connection.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()
        args._shared_browser = True
        status(f'🌐 v{VERSION}: opened shared downloader browser (1/10 tabs).')
        return None, SharedTabContext(context, page, connection)
    finally:
        release_profile_lease(lease)


def open_browser_context(playwright, args, status=None):
    """Open Chrome, automatically isolating concurrent persistent profiles.

    Chrome deliberately refuses two persistent contexts using one user-data
    directory.  The old implementation surfaced that lock as a fatal error.
    We first try the familiar reusable profile; if it is busy, this run gets a
    unique sibling profile instead of failing the whole job.  An explicit
    ``--profile-dir`` is still honored as the preferred profile, but it also
    receives the same automatic fallback so parallel jobs remain possible.
    """
    if (getattr(args, 'shared_browser', False) and not args.headless
            and not args.no_persistent_login):
        return open_shared_browser_tab(playwright, args, status or print)
    launch = {"headless": args.headless, "timeout": BROWSER_LAUNCH_TIMEOUT_MS,
              "args": ([] if args.headless else ["--start-minimized"])}
    if args.browser != "chromium":
        launch["channel"] = args.browser
    try:
        args._playwright_chromium_executable = playwright.chromium.executable_path
    except Exception:
        pass

    def report_status(message: str):
        if status:
            status(message)
        else:
            print(terminal_text(message), file=sys.stderr, flush=True)

    viewport = {"width": 1280, "height": 900}
    if args.no_persistent_login:
        report_status("🌐 Starting an isolated browser session...")
        browser = playwright.chromium.launch(**launch)
        return browser, browser.new_context(viewport=viewport)

    profile_dir = (Path(args.profile_dir).expanduser().resolve()
                   if args.profile_dir else DEFAULT_PROFILE_DIR)
    if not args.profile_dir:
        migrate_legacy_login_profile(profile_dir, report_status)
    profile_dir.mkdir(parents=True, exist_ok=True)
    report_status(f"🔐 Checking reusable browser profile: {profile_dir}")
    lease = acquire_profile_lease(profile_dir)
    profile_busy = lease is None or any(os.path.lexists(str(profile_dir / name)) for name in PROFILE_LOCK_NAMES)
    first_error = None
    if not profile_busy:
        # Capture an idle profile before Chrome can exclusively lock Cookies.
        preserve_login_snapshot(profile_dir, profile_dir, report_status)
        report_status("🌐 Starting the reusable browser session...")
        try:
            protect_foreground_focus(profile_dir)
            context = playwright.chromium.launch_persistent_context(
                str(profile_dir), viewport=viewport, **launch
            )
            args._profile_actual = profile_dir
        except Exception as exc:
            first_error = exc
    else:
        first_error = DownloadError(
            f"The reusable browser profile is already in use: {profile_dir}"
        )
    if first_error is not None:
        release_profile_lease(lease)
        lease = None
        # Clone the login-bearing profile before launching the isolated copy.
        # Chromium's lock is per user-data directory, so each concurrent run
        # gets its own lock while retaining the same cookies/site storage.
        report_status("🔒 Shared browser profile is busy; copying the logged-in profile for this run...")
        fallback_root = profile_dir.parent / PROFILE_FALLBACK_ROOT
        fallback_root.mkdir(parents=True, exist_ok=True)
        fallback = fallback_root / f"run-{os.getpid()}-{uuid.uuid4().hex[:10]}"
        fallback = clone_concurrent_profile(profile_dir, fallback, report_status)
        write_profile_run_marker(fallback, args)
        preserve_login_snapshot(profile_dir, fallback, report_status)
        report_status("🌐 Starting the isolated concurrent browser session...")
        try:
            protect_foreground_focus(fallback)
            context = playwright.chromium.launch_persistent_context(
                str(fallback), viewport=viewport, **launch
            )
        except Exception as second_error:
            raise DownloadError(
                f"Could not open a browser profile at {profile_dir}, and the isolated "
                f"concurrent-run profile {fallback} also failed. The first error was: {first_error}"
            ) from second_error
        args._profile_actual = fallback
        report_status(f"✅ Isolated browser session ready; login copied from the shared profile.")
    args._profile_lease = lease
    # launch_persistent_context returns the context itself; it owns its browser.
    return context, context


def run_page(context):
    """Use Chromium's initial page without activating its window."""
    pages = list(getattr(context, "pages", ()) or ())
    for page in pages:
        try:
            if not page.is_closed():
                return page
        except Exception:
            continue
    page = context.new_page()
    return page


def failed_last(clips: list[Clip], failed_ids: set[tuple[str, str]]) -> list[Clip]:
    """Keep the original listing order while moving failed clips to the end."""
    return sorted(clips, key=lambda clip: (clip.studio_id, clip.id) in failed_ids)


def prepare_selection(ledger: DownloadDatabase, args, clips: list[Clip]):
    """Apply retry, failed-last, and max-clip policy to a cached listing."""
    selected, duplicates = deduplicate(clips)
    retry_ids = getattr(args, "_retry_clip_keys", None)
    if retry_ids is not None:
        selected = [clip for clip in selected if (clip.studio_id, clip.id) in retry_ids]
    failed_ids = ledger.failed_clip_ids()
    selected = failed_last(selected, failed_ids)
    if args.max_clips:
        selected = selected[:args.max_clips]
    return selected, duplicates, failed_ids


def inter_clip_wait(video_already_available: bool, deferred_by_other_run: bool,
                    durations: list[float], unknown_duration: bool, args,
                    clip_had_error: bool = False) -> float:
    """Choose the pause after a clip, keeping failures from looking hung."""
    if args.dry_run:
        seconds = args.page_delay
    elif video_already_available:
        seconds = 0.0
    elif deferred_by_other_run:
        # Another process still owns the media claim; it has not completed for
        # this run yet, so use the short coordination pause rather than the
        # duration-based delay.
        seconds = random_delay(*REUSED_VIDEO_PAUSE_RANGE)
    elif clip_had_error:
        # A missing/failed preview has no trustworthy duration. Do not make a
        # failed clip impose the full 30-second unknown-duration fallback;
        # continue through the queue and leave it for a later failure-only run.
        seconds = random_delay(*REUSED_VIDEO_PAUSE_RANGE)
    else:
        seconds = max(durations) if durations else args.fallback_wait
        if unknown_duration:
            seconds = max(seconds, args.fallback_wait)
    return seconds


def retry_ids_from_source(source: Path) -> tuple[set[tuple[str, str]], str | None, Path | None]:
    """Read failed clip identities from either a JSON report or the DB."""
    source = source.expanduser().resolve()
    if not source.is_file():
        raise DownloadError(f"Retry source does not exist: {source}")
    if source.suffix.casefold() in {".db", ".sqlite", ".sqlite3"}:
        ledger = DownloadDatabase(source)
        try:
            return ledger.failed_clip_ids(), ledger.metadata("listing"), None
        finally:
            ledger.close()
    try:
        report = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DownloadError(f"Could not read retry report: {source}") from exc
    failed: set[tuple[str, str]] = set()
    for entry in report.get("clips", []):
        saved_roles = {item.get("role") for item in entry.get("files", [])}
        unresolved_attempts = any(item.get("role") not in saved_roles
                                  for item in entry.get("media_attempt_errors", []))
        if entry.get("errors") or unresolved_attempts:
            studio = str(report.get("studio_id") or report.get("studio") or "")
            clip_id = str(entry.get("clip_id") or "")
            if studio and clip_id:
                failed.add((studio, clip_id))
    destination = report.get("destination")
    return failed, report.get("listing"), Path(destination) if destination else None


def private_database_path() -> Path:
    """Return the portable private ledger beside the downloader."""
    HISTORY_ROOT.mkdir(parents=True, exist_ok=True)
    return PRIVATE_DATABASE_PATH


def private_report_path(dry_run: bool) -> Path:
    PRIVATE_REPORT_ROOT.mkdir(parents=True, exist_ok=True)
    return PRIVATE_REPORT_ROOT / ("clips4sale-plan.json" if dry_run else "clips4sale-run.json")


def automatic_database_backup(source: Path, *, force: bool = False) -> Path | None:
    """Create/reuse a verified transactionally consistent DB backup.

    The history database is intentionally portable and therefore backed up, but
    copying the whole database on every normal startup defeats the purpose of a
    fast cached-filelist resume. Reuse a recent backup when the source has not
    become newer; maintenance operations can request a fresh copy explicitly.
    """
    source = source.expanduser().resolve()
    if not source.is_file():
        return None
    try:
        private = source == PRIVATE_DATABASE_PATH.resolve()
    except OSError:
        private = False
    root = DATABASE_BACKUP_ROOT if private else source.parent / "backups"
    root.mkdir(parents=True, exist_ok=True)
    if not force:
        try:
            source_mtime = source.stat().st_mtime_ns
            now = time.time()
            recent = sorted(root.glob(f"{source.stem}.*.db"),
                            key=lambda item: item.stat().st_mtime_ns,
                            reverse=True)
            for candidate in recent:
                candidate_stat = candidate.stat()
                if (candidate_stat.st_mtime_ns >= source_mtime and
                        now - candidate_stat.st_mtime <= DATABASE_BACKUP_REUSE_SECONDS):
                    return candidate
        except OSError:
            # A missing/inaccessible backup must never suppress a new attempt.
            pass
    target = collision_path(root / f"{source.stem}.{datetime.now():%Y%m%d-%H%M%S}.{os.getpid()}.db")
    partial = target.with_name(target.name + f".{uuid.uuid4().hex}.part")
    source_db = target_db = None
    try:
        source_db = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=60)
        target_db = sqlite3.connect(str(partial), timeout=60)
        source_db.backup(target_db, pages=256, sleep=0.05)
        target_db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        check = target_db.execute("PRAGMA quick_check").fetchone()
        if not check or str(check[0]).casefold() != "ok":
            raise DownloadError(f"SQLite backup verification failed: {check}")
        target_db.close()
        target_db = None
        source_db.close()
        source_db = None
        partial.rename(target)
        return target
    except Exception as exc:
        # Keep a partial backup for diagnosis. It must never be silently or
        # permanently deleted under Claire's replacement/recycling rules.
        raise DownloadError(f"Could not create automatic database backup; partial preserved at "
                            f"{partial}: {exc}") from exc
    finally:
        if target_db is not None:
            target_db.close()
        if source_db is not None:
            source_db.close()


def recent_history(database: Path, limit: int = 20) -> list[dict]:
    """Read run history without creating or modifying the database."""
    database = database.expanduser().resolve()
    if not database.is_file():
        return []
    connection = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='run_history'"
        ).fetchone()
        if not table:
            return []
        rows = connection.execute(
            """SELECT started_at, finished_at, status, scope_kind, studio_id, category_id,
                      studio, category, discovered, selected, files, errors, destination, listing_url
               FROM run_history ORDER BY started_at DESC LIMIT ?""",
            (int(limit),),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def print_history(limit: int = 20, database: Path | None = None):
    """Print a compact recent-run view for the standalone --history action."""
    database = database or PRIVATE_DATABASE_PATH
    rows = recent_history(database, limit)
    print(terminal_text(f"🗃️ Download history: {database}"))
    if not rows:
        print("No recorded runs yet.")
        return
    for row in rows:
        when = str(row.get("finished_at") or row.get("started_at") or "unknown")[:19].replace("T", " ")
        studio = str(row.get("studio") or f"Studio {row.get('studio_id') or '?'}")
        category = str(row.get("category") or ("All Categories" if row.get("scope_kind") == "studio" else ""))
        scope_name = " - ".join(part for part in (studio, category) if part)
        counts = (f"found {row.get('discovered') if row.get('discovered') is not None else '?'}; "
                  f"selected {row.get('selected') if row.get('selected') is not None else '?'}; "
                  f"files {row.get('files') if row.get('files') is not None else '?'}; "
                  f"errors {row.get('errors') if row.get('errors') is not None else '?'}")
        print(terminal_text(f"🌈 {when}  {row.get('status') or 'unknown':<20}  {scope_name}"))
        print(f"   {counts}")
        print(f"   {row.get('destination') or '(no destination recorded)'}")


def read_jobs_inventory(database: Path) -> tuple[list[dict], int]:
    """Read the same eligible job scopes as the resume menu, without writes."""
    database = Path(database).expanduser().resolve()
    if not database.is_file():
        return [], 0
    connection = sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        if not connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='run_history'"
        ).fetchone():
            return [], 0
        records = connection.execute(
            """SELECT scope_key, scope_kind, studio_id, studio, category,
                      listing_url, status, started_at, owner_pid
               FROM run_history
               ORDER BY started_at DESC, rowid DESC"""
        ).fetchall()
        jobs = []
        seen = set()
        for record in records:
            row = dict(record)
            key = job_identity(row)
            if key in seen:
                continue
            seen.add(key)
            if row['status'] in {'complete', 'planned', 'planned-with-errors', 'superseded', 'pruned'}:
                continue
            if row['status'] == 'running' and not DownloadDatabase._pid_alive(row['owner_pid']):
                row['status'] = 'interrupted'
            jobs.append(row)
        return jobs, len(records) - len(seen)
    finally:
        connection.close()


def job_inventory_type(row: dict) -> str:
    """Name the queued URL's site and scope without opening a browser."""
    url = urlsplit(str(row.get('listing_url') or ''))
    if (url.hostname or '').casefold() in {'x.com', 'www.x.com', 'twitter.com', 'www.twitter.com'}:
        from modes import twitter
        try:
            _, kind, _ = twitter.url_parts(str(row.get('listing_url') or ''))
            return 'Twitter/X ' + {'all': 'account', 'photos': 'photos', 'videos': 'videos',
                                   'post': 'post'}[kind]
        except (ValueError, KeyError):
            return 'Twitter/X other'
    if (url.hostname or '').casefold() in {'fetlife.com', 'www.fetlife.com'}:
        parts = [part.casefold() for part in url.path.split('/') if part]
        if 'pictures' in parts:
            return 'FetLife pictures'
        if 'videos' in parts:
            return 'FetLife videos'
        return 'FetLife account'
    return {
        'studio': 'Clips4Sale studio',
        'studio-category': 'Clips4Sale category',
        'clip': 'Clips4Sale clip',
    }.get(str(row.get('scope_kind') or ''), 'Clips4Sale other')


def print_jobs_summary(database: Path | None = None, input_fn=input) -> int:
    """Count pending/resumable jobs, then optionally print a compact list."""
    database = database or PRIVATE_DATABASE_PATH
    jobs, hidden_duplicates = read_jobs_inventory(database)
    set_console_title(f'Clips4Sale Downloader v{VERSION} — jobs')
    print(terminal_text(f'🌈 Clips4Sale preview downloader v{VERSION} — jobs'))
    print(terminal_text(f'📋 Pending/resumable jobs: {len(jobs)} distinct'))
    if hidden_duplicates:
        print(f'   {hidden_duplicates} older duplicate history entries hidden; no records deleted.')
    from collections import Counter
    types = Counter(job_inventory_type(row) for row in jobs)
    states = Counter(str(row.get('status') or 'unknown') for row in jobs)
    print('Types: ' + (', '.join(f'{name}: {count}' for name, count in sorted(types.items())) or 'none'))
    print('States: ' + (', '.join(f'{name}: {count}' for name, count in sorted(states.items())) or 'none'))
    if not jobs:
        return 0
    try:
        answer = input_fn('Display all jobs, newest first? [y/N]: ').strip().casefold()
    except EOFError:
        answer = ''
    if answer not in {'y', 'yes'}:
        return 0
    width = max(30, shutil.get_terminal_size((120, 30)).columns - 1)
    for number, row in enumerate(jobs, 1):
        kind = job_inventory_type(row)
        state = str(row.get('status') or 'unknown')
        if kind.startswith(('FetLife', 'Twitter/X')):
            path = [part for part in urlsplit(str(row.get('listing_url') or '')).path.split('/') if part]
            label = path[1] if path and path[0].casefold() == 'users' and len(path) > 1 else (path[0] if path else '?')
        else:
            label = str(row.get('studio') or f"Studio {row.get('studio_id') or '?'}")
            if row.get('category'):
                label += ' / ' + str(row['category'])
        label = label if len(label) <= 36 else label[:33] + '...'
        when = str(row.get('started_at') or '')[:10]
        line = f"{number:4}. {when} {kind} [{state}] {label} | {row.get('listing_url') or ''}"
        print(line if len(line) <= width else line[:max(0, width - 3)] + '...')
    return 0


def quality_review_line(label: str, text: str, colour: str, compare: str | None = None,
                        strike: bool = False) -> str:
    """Fit a colored review line to the terminal; bold changed filename tokens."""
    from tqdm.utils import disp_len
    width = max(12, shutil.get_terminal_size((100, 30)).columns - 2)
    budget = max(4, width - disp_len(label))
    def shorten(value):
        if disp_len(value) <= budget:
            return value
        left, right = '', ''
        half = max(1, (budget - 3) // 2)
        for char in value:
            if disp_len(left + char) > half:
                break
            left += char
        for char in reversed(value):
            if disp_len(char + right) > budget - 3 - disp_len(left):
                break
            right = char + right
        return left + '...' + right
    text = shorten(text)
    if compare is not None:
        first = re.findall(r'\s+|\w+|[^\w\s]', shorten(compare))
        second = re.findall(r'\s+|\w+|[^\w\s]', text)
        text = ''.join((''.join(second[j:k]) if tag == 'equal' else
                        '\x1b[1m' + ''.join(second[j:k]) + '\x1b[22m')
                       for tag, a, b, j, k in difflib.SequenceMatcher(None, first, second).get_opcodes())
    if strike:
        text = '\x1b[9m' + text + '\x1b[29m'
    return terminal_text(f'{colour}{label}{text}\x1b[0m')


def kill_redundant_videos(folder: Path, ffprobe: str, ffmpeg: str, input_fn=input) -> int:
    """Review filename edition matches; recycle only explicitly approved files."""
    from send2trash import send2trash
    from clairecjs_utils.claire_progressbar import RainbowTqdm
    release_menu_terminal()
    groups = {}
    print(quality_review_line('🧹 ', f'v{VERSION}: checking local quality editions', '\x1b[96m'))
    for path in RainbowTqdm(folder.rglob('*'), desc='Scanning files', unit='file', leave=False):
        if not path.is_file() or path.suffix.casefold() not in VIDEO_EXTENSIONS:
            continue
        if re.search(r'-(?:preview-gif|image|thumbnail)(?:-\d+)?$', path.stem, re.I):
            continue
        fields = path.stem.split(' - ', 2)
        if len(fields) != 3:
            continue
        studio, category, title = fields
        quality = quality_score({'title': title})[0]
        if not quality:
            continue
        key = (studio.casefold(), title_key(title))
        groups.setdefault(key, []).append((path, quality))
    candidates = [items for items in groups.values() if len({q for _, q in items}) > 1]
    print(quality_review_line('🧹 ', f'Found {len(candidates)} possible quality edition groups.', '\x1b[96m'))
    ledger = None
    recycled = 0
    try:
        for number, items in enumerate(candidates, 1):
            print()
            print(quality_review_line('🧹 ', f'Checking group {number}/{len(candidates)}', '\x1b[95m'), flush=True)
            verified = []
            for path, advertised in RainbowTqdm(items, desc='Verifying editions', unit='file', leave=False):
                try:
                    info = probe_video(path, ffprobe)
                    if info['width'] <= 0 or info['height'] <= 0:
                        raise DownloadError('Invalid dimensions')
                    verified.append((path, advertised, info, path.stat()))
                except Exception as exc:
                    print(quality_review_line('⚠️ PRESERVE: ', f'{path.name}: {exc}', '\x1b[93m'))
            if len(verified) < 2:
                continue
            verified.sort(key=lambda item: (item[1], item[2]['width']*item[2]['height']), reverse=True)
            keep, keep_quality, keep_info, keep_stat = verified[0]
            studio = keep.stem.split(' - ', 2)[0]
            categories = {item[0].stem.split(' - ', 2)[1] for item in verified}
            print(quality_review_line('🎬 STUDIO: ', studio, '\x1b[95m'))
            if len(categories) == 1:
                print(quality_review_line('🏷️ CATEGORY: ', next(iter(categories)), '\x1b[96m'))
            def display_title(path):
                fields = path.stem.split(' - ', 2)
                return (' - '.join(fields[1:]) if len(categories) > 1 else fields[2]) + path.suffix
            def row_prefix(label, quality, info):
                from tqdm.utils import disp_len
                padded = label + ' ' * max(0, 12 - disp_len(label))
                return (f'{padded} {quality:>4}p label | '
                        f'{info["width"]:>4}x{info["height"]:<4} | {info["duration"]:>7.2f}s | ')
            print(quality_review_line(row_prefix('✅ KEEP:', keep_quality, keep_info),
                                      display_title(keep), '\x1b[92m'))
            eligible = []
            for path, quality, info, stat in verified[1:]:
                if quality >= keep_quality:
                    continue
                print(quality_review_line(row_prefix('♻️ RECYCLE:', quality, info),
                                          display_title(path), '\x1b[93m', display_title(keep)))
                if abs(keep_info['duration']-info['duration']) > max(1, info['duration']*.02):
                    print(quality_review_line('⚠️ ', 'Duration differs: preserving both editions.', '\x1b[93m'))
                    continue
                if abs(keep_info['width']/keep_info['height'] - info['width']/info['height']) > .03:
                    print(quality_review_line('⚠️ ', 'Aspect ratio differs: preserving both crops.', '\x1b[93m'))
                    continue
                if keep_info['width'] < info['width'] or keep_info['height'] < info['height']:
                    print(quality_review_line('⚠️ ', 'Keeper has smaller actual dimensions: preserving both.', '\x1b[93m'))
                    continue
                eligible.append((path, quality, info, stat))
            if not eligible:
                continue
            answer = input_fn(f'\x1b[96mRecycle all {len(eligible)} eligible lower-quality files above? '
                              '\x1b[92m[Y]es (ENTER=Y)\x1b[96m / \x1b[91m[N]o\x1b[96m / \x1b[93m[X] stop\x1b[0m: ').strip().casefold()
            if answer in {'x', 'stop'}:
                return 0
            if answer not in {'', 'y', 'yes'}:
                continue
            keeper_manifest = verify_saved_file(keep, 'preview', ffprobe, ffmpeg)
            for path, quality, info, stat in eligible:
                # Recheck after the human review; never remove an entry whose
                # file or keeper changed while the prompt was waiting.
                if (path.stat().st_mtime_ns, path.stat().st_size) != (stat.st_mtime_ns, stat.st_size) or (
                    keep.stat().st_mtime_ns, keep.stat().st_size) != (keep_stat.st_mtime_ns, keep_stat.st_size):
                    print(quality_review_line('⚠️ ', 'Files changed during review: preserving both.', '\x1b[93m'))
                    continue
                if ledger is None and PRIVATE_DATABASE_PATH.is_file():
                    automatic_database_backup(PRIVATE_DATABASE_PATH, force=True)
                    ledger = DownloadDatabase(PRIVATE_DATABASE_PATH)
                if ledger is not None:
                    busy = ledger.connection.execute("SELECT 1 FROM media WHERE path IN (?, ?) AND status='processing'",
                                                     (str(path), str(keep))).fetchone()
                    if busy:
                        print(quality_review_line('⚠️ ', 'A downloader owns one of these paths: preserving both.', '\x1b[93m'))
                        continue
                send2trash(str(path))
                recycled += 1
                if ledger is not None:
                    with ledger.connection:
                        ledger.connection.execute(
                            'UPDATE media SET path=?, bytes=?, duration=?, width=?, height=?, sha256=?, content_hash=?, '
                            'mtime_ns=?, verified_at=? WHERE path=?',
                            (str(keep), keeper_manifest['bytes'], keeper_manifest['duration'], keeper_manifest['width'],
                             keeper_manifest['height'], keeper_manifest['sha256'], keeper_manifest['content_hash'],
                             keeper_manifest['mtime_ns'], keeper_manifest['verified_at'], str(path)))
                print(quality_review_line(row_prefix('♻️ Recycled:', quality, info),
                                          display_title(path), '\x1b[91m', strike=True))
    finally:
        if ledger is not None:
            ledger.close()
        print(quality_review_line('✅ ', f'Recycled {recycled} lower-quality file(s).', '\x1b[92m'))
    return 0


def kill_tracked_browsers() -> int:
    if not BROWSER_REGISTRY.is_file():
        print("No downloader-owned browser windows are recorded.")
        return 0
    try:
        entries = json.loads(BROWSER_REGISTRY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        entries = []
    live = [item for item in entries if isinstance(item, dict) and item.get("pid")]
    if not live:
        print("No downloader-owned browser windows are recorded.")
        return 0
    print("Downloader-owned browser windows:")
    for index, item in enumerate(live, 1):
        print(f"  {index}. PID {item['pid']} — {item.get('url', '(unknown URL)')}")
    answer = input("Kill these windows? [y/N]: ").strip().casefold()
    if answer not in {"y", "yes"}:
        return 0
    for item in live:
        subprocess.run(["taskkill", "/PID", str(item["pid"]), "/T", "/F"],
                       capture_output=True, text=True, check=False)
    BROWSER_REGISTRY.write_text("[]\n", encoding="utf-8")
    print(f"Killed {len(live)} downloader-owned browser process(es).")
    return 0


def prune_old_jobs(database: Path, input_fn=input) -> None:
    """Archive finished jobs below a chosen error rate; retain their durable records."""
    while True:
        answer = input_fn('Maximum error rate for completion [5%]: ').strip().rstrip('%')
        try:
            threshold = float(answer or '5')
            if math.isfinite(threshold) and 0 <= threshold <= 100:
                break
        except ValueError:
            pass
        print('Enter a percentage from 0 to 100.')
    ledger = DownloadDatabase(database)
    try:
        rows = ledger.connection.execute(
            "SELECT * FROM run_history WHERE status='complete-with-errors' "
            "ORDER BY started_at DESC"
        ).fetchall()
        active = active_run_scopes()
        eligible = []
        for row in rows:
            total = int(row['selected'] or 0)
            errors = int(row['errors'] or 0)
            if total > 0 and 100 * errors / total < threshold and row['scope_key'] not in active:
                eligible.append((dict(row), 100 * errors / total))
        if not eligible:
            print(f'No finished jobs have an error rate below {threshold:g}%.')
            return
        rest, count, backed_up = False, 0, False
        for row, rate in eligible:
            label = ' - '.join(str(part) for part in (row.get('studio') or row['studio_id'],
                                                     row.get('category')) if part)
            print(f"Prune {label}: {row['selected']} clips; {row['errors']} errors ({rate:.2f}%)?")
            while not rest:
                answer = input_fn('[Y]es / [N]o / [R]est yes / [X] stop (no to all remaining): ').strip().casefold()
                if answer in {'x', 'never', 'stop', 'no for the rest'}:
                    print(f'Pruned {count} jobs; history and downloaded files retained.')
                    return
                if answer in {'', 'n', 'no', 'y', 'yes', 'r', 'rest'}:
                    break
            if not rest and answer not in {'y', 'yes', 'r', 'rest'}:
                continue
            rest = rest or answer in {'r', 'rest'}
            if not backed_up:
                automatic_database_backup(database, force=True)
                backed_up = True
            with ledger.connection:
                ledger.set_metadata(**{f"pruned-run::{row['run_id']}": row})
                ledger.connection.execute("UPDATE run_history SET status='pruned' WHERE run_id=?",
                                          (row['run_id'],))
            count += 1
        print(f'Pruned {count} jobs; history and downloaded files retained.')
    finally:
        ledger.close()


def release_menu_terminal() -> None:
    """Release inherited status-row scrolling locks before interactive menus."""
    for stream in (sys.stdout, sys.stderr):
        if getattr(stream, 'isatty', lambda: False)():
            # DECSTBM (reset scrolling margins) homes the cursor. Preserve
            # its position so the next prompt does not overwrite the screen.
            stream.write('\x1b7\x1b[0m\x1b[r\x1b8\x1b[?25h')
            stream.flush()
            break


def job_menu_input(prompt: str) -> str:
    """Read a selection, handling refresh keys before the console line editor."""
    if os.name != 'nt' or not sys.stdin.isatty() or not sys.stdout.isatty():
        return input(prompt)
    import msvcrt
    print(prompt, end='', flush=True)
    characters = []
    while True:
        key = msvcrt.getwch()
        if key in ('\x00', '\xe0'):
            special = msvcrt.getwch()
            if special == '?':  # Windows F5 scan code
                print()
                return 'l'
            continue
        if key == '\x12':
            print()
            return 'l'
        if key == '\x03':
            raise KeyboardInterrupt
        if key == '\x1a':
            raise EOFError
        if key in ('\r', '\n'):
            print()
            return ''.join(characters)
        if key == '\b':
            if characters:
                characters.pop()
                print('\b \b', end='', flush=True)
        elif key.isprintable():
            if not characters and key.casefold() in {'p', 'a', 'f', 'c', 't', 'm'}:
                print(key, flush=True)
                return key.casefold()
            characters.append(key)
            print(key, end='', flush=True)


def choose_resumable_run(database: Path | None = None) -> list[dict] | None:
    while True:
        release_menu_terminal()
        result = _choose_resumable_run_once(database)
        if result != 'refresh':
            return result


def order_bulk_jobs(rows, choice):
    """Sort selected jobs; missing error-rate information always goes last."""
    result = list(rows)
    if choice == '1':
        random.shuffle(result)
    elif choice in {'2', '3'}:
        result.sort(key=lambda row: str(row.get('started_at') or ''), reverse=choice == '2')
    elif choice in {'4', '5'}:
        def rate(row):
            total = row.get('selected') or row.get('discovered')
            errors = row.get('errors')
            if not total or errors is None:
                return (1, 0.0)
            value = max(0.0, min(1.0, float(errors) / float(total)))
            return (0, -value if choice == '4' else value)
        result.sort(key=rate)
    return result


def choose_bulk_job_order(rows):
    print('\n📋 Choose the order for selected jobs:')
    print('  1. 🎲 Random')
    print('  2. 🆕 Newest first (default)')
    print('  3. 🕰️ Oldest first')
    print('  4. 🔴 Highest error rate first')
    print('  5. 🟢 Lowest error rate first')
    print('  0. Cancel')
    while True:
        choice = job_menu_input('Order [1–5, Enter=2, 0=cancel]: ').strip()
        if choice == '0':
            return None
        if choice in {'', '1', '2', '3', '4', '5'}:
            return order_bulk_jobs(rows, choice or '2')
        print('Choose 1–5, or 0 to cancel.')


def parse_job_numbers(answer: str, total: int) -> list[int]:
    """Parse ordered menu indices; a plain 123 is job 123, S123 is 1,2,3."""
    ordered = []
    for token in re.split(r"[\s,]+", answer.strip().casefold()):
        if not token:
            continue
        if re.fullmatch(r"\d+-\d+", token):
            first, last = (int(part) for part in token.split('-', 1))
            step = 1 if first <= last else -1
            ordered.extend(range(first, last + step, step))
        elif re.fullmatch(r"s\d+", token):
            ordered.extend(int(char) for char in token[1:])
        elif token.isdigit():
            ordered.append(int(token))
        else:
            raise ValueError('Use job numbers, ranges, or S123 for jobs 1,2,3.')
    if not ordered or any(number < 1 or number > total for number in ordered):
        raise ValueError(f'Choose jobs numbered 1–{total}.')
    return list(dict.fromkeys(ordered))


def mark_jobs_caught_up(database: Path, rows: list[dict], input_fn=job_menu_input) -> int:
    """Append manual completion markers without opening pages or checking files."""
    answer = input_fn('Mark which job numbers caught up? (list/range, A=all, Enter=cancel): ').strip().casefold()
    if not answer:
        return 0
    try:
        numbers = list(range(1, len(rows) + 1)) if answer in {'a', 'all'} else parse_job_numbers(answer, len(rows))
    except ValueError as exc:
        print(exc)
        return 0
    candidates = [rows[number - 1] for number in numbers]
    print(terminal_text(f'📅 Mark {len(candidates)} selected job(s) caught up now. No browsing or downloading will occur.'))
    if input('Type YES to save these caught-up dates in private history: ').strip().casefold() != 'yes':
        print('No jobs changed.')
        return 0
    ledger = DownloadDatabase(database)
    marked = 0
    try:
        for row in candidates:
            key = row['scope_key']
            current = ledger.connection.execute(
                'SELECT status, owner_pid FROM run_history WHERE scope_key=? '
                'ORDER BY started_at DESC, rowid DESC LIMIT 1', (key,)
            ).fetchone()
            if (not current or current['status'] == 'complete' or
                    (current['status'] == 'running' and ledger._pid_alive(current['owner_pid'])) or
                    job_is_reserved(key)):
                print(terminal_text(f"↩️ Skipped active/already complete job: {row['listing_url']}"))
                continue
            scope = ListingScope(key, row['scope_kind'], row['studio_id'], row.get('category_id'))
            if scope.studio_id in {'fetlife', 'twitter'}:
                from modes import fetlife
                destination = fetlife.account_library_root()
            else:
                destination = Path(row.get('destination') or DEFAULT_DESTINATION)
            run_id = ledger.start_scope_run(scope, row['listing_url'], destination)
            ledger.finish_scope_run(run_id, {
                'studio': row.get('studio'), 'category': row.get('category'),
                'manual_caught_up': True, 'completed': True,
                'discovered': row.get('discovered'), 'selected': row.get('selected'),
                'clips': [], 'errors': [],
            })
            ledger.supersede_prior_runs(scope, run_id)
            marked += 1
            print(terminal_text(f"✅ Caught up: {row['listing_url']}"))
    finally:
        ledger.close()
    print(terminal_text(f'📅 Recorded {marked} caught-up job(s) in {database}.'))
    return marked


def _choose_resumable_run_once(database: Path | None = None):
    """Show incomplete jobs and accept one, many, ranges, or all."""
    database = database or PRIVATE_DATABASE_PATH
    if not database.is_file():
        return None
    ledger = DownloadDatabase(database)
    try:
        rows = ledger.resumable_runs()
    finally:
        ledger.close()
    if not rows:
        print("No incomplete jobs are available to resume.")
        return None
    page_size = 25
    pages = (len(rows) + page_size - 1) // page_size
    page = 0

    def show_page():
        start = page * page_size
        end = min(start + page_size, len(rows))
        print(terminal_text(f"\n🔁 Incomplete jobs (newest first): {len(rows)} distinct jobs; "
                            f"page {page + 1}/{pages}, showing {start + 1}–{end}"))
        for index in range(start, end):
            row = rows[index]
            when = str(row.get("finished_at") or row.get("started_at") or "unknown")[:19].replace("T", " ")
            scope = " - ".join(part for part in (
                row.get("studio") or f"Studio {row.get('studio_id') or '?'}",
                row.get("category") or ("All Categories" if row.get("scope_kind") == "studio" else ""),
            ) if part)
            status = row.get('status') or 'unknown'
            if status == 'running':
                status_text, colour = 'currently running', '\x1b[93m'
            elif status == 'queued-for-later':
                status_text, colour = 'queued for later', '\x1b[94m'
            elif status == 'queued':
                status_text, colour = 'queued in another instance', '\x1b[94m'
            elif status == 'complete-with-errors':
                status_text, colour = 'complete with errors', '\x1b[91m'
            else:
                status_text, colour = 'interrupted', '\x1b[95m'
            print(f"  \x1b[96m{index + 1}. {scope}\x1b[0m [{colour}{status_text}\x1b[0m; {when}]")
            if status == 'complete-with-errors':
                total = int(row.get('selected') or row.get('discovered') or 0)
                errors = int(row.get('errors') or 0)
                success = max(0, total - errors)
                success_pct = round((success / total) * 100) if total else 0
                error_pct = max(0, 100 - success_pct)
                print(f"     {success + errors} clips: {success} ({success_pct}%) success, "
                      f"{errors} ({error_pct}%) error")
            print(f"     \x1b[94mURL: {row.get('listing_url')}\x1b[0m\n"
                  f"     \x1b[92mSave: {row.get('destination') or '(choose destination again)'}\x1b[0m")
        print("N=next page, B=previous page, G=go to page; A/F/C/T select from ALL pages.")

    show_page()
    while True:
        answer = job_menu_input("Resume which job? (number/range/list, A=all, F=FetLife, C=Clips4Sale, T=Twitter/X, M=mark caught up, N/B/G=pages, P=prune, L/?=refresh, Enter=cancel): ").strip().casefold()
        if answer in {'l', '?', '\x12', '\x1b[15~'}:
            return 'refresh'
        if answer == 'p':
            prune_old_jobs(database)
            return 'refresh'
        if answer == 'm':
            mark_jobs_caught_up(database, rows)
            return 'refresh'
        if answer in {'n', 'b'}:
            new_page = page + (1 if answer == 'n' else -1)
            if 0 <= new_page < pages:
                page = new_page
                show_page()
            else:
                print('Already at the last page.' if answer == 'n' else 'Already at the first page.')
            continue
        if answer == 'g':
            requested = job_menu_input(f'Go to page (1–{pages}): ').strip()
            if requested.isdigit() and 1 <= int(requested) <= pages:
                page = int(requested) - 1
                show_page()
            else:
                print(f'Enter a page number from 1 to {pages}.')
            continue
        if not answer:
            return None
        if answer in {"a", "all", "f", "fetlife", "c", "clips4sale", "t", "twitter"}:
            filtered = [row for row in rows if answer in {'a', 'all'} or
                        (urlsplit(str(row.get('listing_url') or '')).hostname or '').casefold()
                        in ({'fetlife.com', 'www.fetlife.com'} if answer in {'f', 'fetlife'}
                            else {'x.com', 'www.x.com', 'twitter.com', 'www.twitter.com'} if answer in {'t', 'twitter'}
                            else {'clips4sale.com', 'www.clips4sale.com'})]
            if not filtered:
                print('No listed jobs match that selection.')
                continue
            ordered = choose_bulk_job_order(filtered)
            if ordered is None:
                continue
            reserved = reserve_job_selection(ordered)
            if reserved:
                return reserved
            print('All listed jobs are already running or queued. Press L to refresh.')
            continue
        try:
            ordered_numbers = parse_job_numbers(answer, len(rows))
            reserved = reserve_job_selection([rows[number - 1] for number in ordered_numbers])
            if reserved:
                return reserved
            print('Those jobs are already running or queued. Press L to refresh.')
            continue
        except ValueError:
            pass
        print("Enter job numbers or ranges (e.g. 123 or 8,4 or 1-3); S123 selects 1,2,3.")


def run_doctor(config: dict, args, output: Path, *, force: bool = False) -> dict:
    """Run portable health checks once per local day, or whenever forced."""
    database = private_database_path()
    ledger = DownloadDatabase(database)
    today = datetime.now().date().isoformat()
    try:
        if not force and config.get("daily_doctor", True) and ledger.metadata("last-doctor-date") == today:
            return {"date": today, "skipped": True, "reason": "already checked today"}
        if not force and not config.get("daily_doctor", True):
            return {"date": today, "skipped": True, "reason": "disabled in config"}
        checks: list[dict] = []

        def add(name: str, ok: bool, detail: str):
            checks.append({"name": name, "ok": bool(ok), "detail": detail})

        ffprobe_path = shutil.which(getattr(args, "ffprobe", "ffprobe"))
        ffmpeg_path = shutil.which(getattr(args, "ffmpeg", "ffmpeg"))
        add("ffprobe", bool(ffprobe_path), ffprobe_path or "not found")
        add("ffmpeg", bool(ffmpeg_path), ffmpeg_path or "not found")
        try:
            import playwright.sync_api  # noqa: F401
            add("Playwright", True, "Python package available")
        except ImportError as exc:
            add("Playwright", False, str(exc))
        try:
            import PIL
            add("Pillow", True, getattr(PIL, "__version__", "available"))
        except ImportError as exc:
            add("Pillow", False, str(exc))
        try:
            import send2trash  # noqa: F401
            add("Recycle Bin", True, "send2trash available")
        except ImportError as exc:
            add("Recycle Bin", False, str(exc))
        browser = browser_executable_for(args)
        add("browser", bool(browser) or args.browser == "chromium",
            str(browser) if browser else f"{args.browser} executable checked by Playwright at launch")
        for label, folder in (("config folder", CONFIG_ROOT), ("private history", HISTORY_ROOT),
                              ("destination", output)):
            try:
                folder.mkdir(parents=True, exist_ok=True)
                writable = os.access(folder, os.W_OK)
            except OSError as exc:
                writable = False
                detail = str(exc)
            else:
                detail = str(folder)
            add(label, writable, detail)
        try:
            quick = ledger.connection.execute("PRAGMA quick_check").fetchone()
            add("history database", bool(quick and str(quick[0]).casefold() == "ok"),
                str(quick[0] if quick else "no result"))
        except sqlite3.Error as exc:
            add("history database", False, str(exc))
        try:
            free = shutil.disk_usage(output).free
            add("free disk space", free >= 512 * 1024 * 1024, f"{free / 1073741824:.1f} GiB free")
        except OSError as exc:
            add("free disk space", False, str(exc))
        summary = {"date": today, "skipped": False, "ok": all(item["ok"] for item in checks),
                   "checks": checks}
        ledger.set_metadata(**{"last-doctor-date": today, "last-doctor-summary": summary})
        print(terminal_text(f"\n🩺 Daily doctor — {today}"))
        for item in checks:
            icon = "✅" if item["ok"] else "⚠️"
            print(terminal_text(f"  {icon} {item['name']}: {item['detail']}"))
        return summary
    finally:
        ledger.close()


def notify_completion(output: Path, status: int) -> bool:
    """Show a topmost Windows completion window so background runs are visible."""
    if os.name != "nt":
        return False
    title = f"Clips4Sale downloader v{VERSION}"
    if status == 0:
        message = f"Download run complete.\n\nSaved in:\n{output}"
        icon = 0x00000040  # MB_ICONINFORMATION
    else:
        message = f"Download run finished with errors.\n\nCheck the report for:\n{output}"
        icon = 0x00000030  # MB_ICONWARNING
    try:
        ctypes.windll.user32.MessageBoxW(
            None, message, title, 0x00000000 | icon | 0x00010000 | 0x00040000
        )
        return True
    except (AttributeError, OSError):
        return False


def print_completion_console(output: Path, status: int, studio: str = "", category: str = "",
                             processed: int | None = None, errors: int | None = None,
                             total: int | None = None) -> None:
    """Print a prominent two-line completion banner; do not open a popup."""
    title = "🌈 DOWNLOAD COMPLETE" if status == 0 else "⚠️ RUN FINISHED WITH ERRORS"
    scope = " - ".join(part for part in (studio, category) if part) or "Studio complete"
    detail = f"🎬 {scope}"
    detail2 = f"📁 {output}"
    count_line = ""
    if processed is not None:
        denominator = max(1, int(total or processed))
        fraction = max(0.0, min(1.0, processed / denominator))
        red = int(255 * (1 - fraction))
        green = int(220 * fraction)
        count_colour = f"\x1b[38;2;{red};{green};40m"
        error_colour = "\x1b[38;2;80;220;100m" if not errors else "\x1b[38;2;255;120;40m"
        count_line = f"{count_colour}📊 {processed}/{total or processed} clips processed\x1b[0m  {error_colour}{errors or 0} clips with errors\x1b[0m"
    width = max(44, len(title), len(detail), len(detail2), len(count_line)) + 4
    border = "═" * width
    print(terminal_text(f"\n╔{border}╗"))
    print(terminal_text(f"║ {title.center(width - 2)} ║"))
    print(terminal_text(f"║ {detail.center(width - 2)} ║"))
    if count_line:
        print(terminal_text(f"║ {count_line.center(width - 2)} ║"))
    print(terminal_text(f"║ {detail2.center(width - 2)} ║"))
    print(terminal_text(f"╚{border}╝"), flush=True)


def run(args, output: Path, ffprobe: str) -> int:
    set_console_title(f"Clips4Sale Downloader v{VERSION} — opening history")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise DownloadError("Install dependencies: python -m pip install -r requirements.txt") from exc
    ffmpeg = shutil.which(getattr(args, "ffmpeg", "ffmpeg"))
    if not ffmpeg and not args.dry_run:
        raise DownloadError("ffmpeg is required to embed video categories. Install FFmpeg or use --ffmpeg PATH.")
    database_started = time.monotonic()
    print(terminal_text("⏳ Opening the resume database..."), file=sys.stderr, flush=True)
    database_path = private_database_path()
    database_backup = None
    database_backup_error = None
    if database_path.is_file():
        try:
            database_backup = automatic_database_backup(database_path)
            if database_backup:
                print(terminal_text(f"🛟 Database backup: {database_backup}"), file=sys.stderr, flush=True)
        except DownloadError as exc:
            database_backup_error = str(exc)
            print(terminal_text(f"⚠️ {exc}"), file=sys.stderr, flush=True)
    ledger = DownloadDatabase(database_path)
    print(terminal_text(f"✅ Resume database ready in {time.monotonic() - database_started:.1f}s"),
          file=sys.stderr, flush=True)
    legacy_databases = [output / DEFAULT_DATABASE_NAME]
    if ledger.path.resolve() == PRIVATE_DATABASE_PATH.resolve():
        legacy_databases[0:0] = [LEGACY_APPDATA_DATABASE_PATH, LEGACY_TEMP_DATABASE_PATH,
                                 LEGACY_PRIVATE_DATABASE_PATH]
    imported_legacy: list[str] = []
    for legacy_database in dict.fromkeys(path.expanduser() for path in legacy_databases):
        if not legacy_database.is_file() or legacy_database.resolve() == ledger.path.resolve():
            continue
        print(terminal_text(f"🔄 Checking legacy history: {legacy_database}"),
              file=sys.stderr, flush=True)
        legacy_started = time.monotonic()
        if ledger.merge_legacy(legacy_database):
            imported_legacy.append(str(legacy_database))
        print(terminal_text(f"✅ Legacy history check finished in {time.monotonic() - legacy_started:.1f}s"),
              file=sys.stderr, flush=True)
    retry_ids = getattr(args, "_retry_clip_keys", None)
    retry_source = getattr(args, "retry_failures", None)
    if retry_ids is None and retry_source:
        retry_ids, _, _ = retry_ids_from_source(Path(retry_source))
    report: dict = {
        "listing": args.url, "destination": str(output), "database": str(ledger.path),
        "version": VERSION, "pid": os.getpid(),
        "started": datetime.now().isoformat(), "dry_run": args.dry_run,
        "resumed": not getattr(args, "fresh", False),
        "retry_failures_only": bool(retry_source), "clips": [], "errors": [],
    }
    if database_backup:
        report["database_backup"] = str(database_backup)
    if database_backup_error:
        report["database_backup_error"] = database_backup_error

    def ensure_database_backup():
        nonlocal database_backup, database_backup_error
        if database_backup is not None or database_backup_error is not None:
            return
        try:
            database_backup = automatic_database_backup(database_path)
            if database_backup:
                report["database_backup"] = str(database_backup)
        except DownloadError as exc:
            database_backup_error = str(exc)
            report["database_backup_error"] = database_backup_error
            print(terminal_text(f"⚠️ {exc}"), file=sys.stderr, flush=True)

    if imported_legacy:
        report["legacy_databases_imported"] = imported_legacy
    if getattr(args, "clean_old_variants", False):
        report["old_variant_cleanup"] = clean_old_variants(ledger, output)

    verified_clip_cache: dict[tuple[str, str], list[dict]] = {}

    def completed_media(clip: Clip) -> list[dict]:
        key = (clip.studio_id, clip.id)
        if key not in verified_clip_cache:
            verified_clip_cache[key] = ledger.verified_completed_media(
                clip, ffprobe, ffmpeg or getattr(args, "ffmpeg", "ffmpeg")
            )
        return verified_clip_cache[key]

    ledger.set_metadata(listing=args.url, destination=str(output))
    scope = listing_scope(args.url)
    if not claim_queue_job(scope.key):
        raise DownloadError('This job belongs to another instance. Use the resume menu to transfer it here.')
    prior_scope = ledger.previous_scope_activity(scope)
    run_history_id = ledger.start_scope_run(scope, args.url, output)
    args._history_run_id = run_history_id
    args._history_scope_key = scope.key
    register_active_run(scope.key, run_history_id)
    ledger.supersede_prior_runs(scope, run_history_id)
    report["history_scope"] = {"key": scope.key, "kind": scope.kind,
                               "studio_id": scope.studio_id, "category_id": scope.category_id}
    report["history_run_id"] = run_history_id
    if prior_scope:
        report["prior_scope_activity"] = prior_scope
    # Resolve the durable filelist before importing Playwright or touching a
    # browser profile.  A completed cached listing is enough to resume a run
    # whose files are already present, so that common case should not launch
    # Chrome at all.
    cache_started = time.monotonic()
    existing_listing = ledger.cached_discovery(args.url)
    cache_info = ledger.discovery_cache_info(args.url)
    completed_scan = ledger.completed_scope_activity(scope) if scope.kind != 'clip' else None
    previously_scanned_ids = ({(clip.studio_id, clip.id) for clip in existing_listing[0]}
                              if completed_scan and existing_listing else set())
    trust_completed_scan = False
    cached_listing = None if args.refresh_listing else existing_listing
    rescan_previous: list[Clip] | None = (existing_listing[0] if args.refresh_listing and existing_listing else None)
    if existing_listing and not args.dry_run:
        prior_clips, prior_studio, prior_category = existing_listing
        complete_scope_clips, _ = deduplicate(prior_clips)
        cache_is_complete = bool(complete_scope_clips) and all(
            completed_media(clip) for clip in complete_scope_clips
        )
        if (cache_is_complete or completed_scan) and not args.refresh_listing and scope.kind != "clip":
            completion = ledger.completed_scope_activity(scope) or prior_scope or cache_info or {}
            completed_at = completion.get("finished_at") or completion.get("completed_at") \
                or completion.get("started_at") or "an earlier date"
            if ask_rescan(scope, completed_at, prior_studio, prior_category, headless=args.headless):
                cached_listing = None
                rescan_previous = prior_clips
                report["rescan_requested"] = True
            else:
                report["rescan_requested"] = False
                trust_completed_scan = bool(completed_scan)
        elif args.refresh_listing:
            report["rescan_requested"] = True
    if prior_scope and not existing_listing:
        when = prior_scope.get("finished_at") or prior_scope.get("started_at") or "an earlier date"
        print(terminal_text(f"⚠️ History reminder: {scope.description} has earlier history from {when}."),
              file=sys.stderr, flush=True)
    print(terminal_text(f"🗃️ Listing cache lookup finished in {time.monotonic() - cache_started:.1f}s"),
          file=sys.stderr, flush=True)
    log_path = None
    log_file = None
    try:
        log_path, log_file = open_run_log()
        report["logfile"] = str(log_path)
    except OSError as exc:
        report["errors"].append(f"Could not create logfile in {LOG_DIRECTORY}: {exc}")
        print(f"Warning: could not create logfile in {LOG_DIRECTORY}: {exc}", file=sys.stderr)
    panel = ProgressPanel(log_file)
    startup_draw = getattr(panel, "draw_status", None)

    def startup_status(text):
        # Startup has no clip/transfer log yet. Record every phase and clone
        # progress update so a stall can be tied to a specific file/operation.
        print(terminal_text(text), file=sys.stderr, flush=True)
        set_console_title(f"Clips4Sale Downloader v{VERSION} — {re.sub(r'^[^A-Za-z0-9]+', '', text)}")
        if log_file:
            log_file.write(f"{datetime.now().isoformat(timespec='seconds')} {text}\n")
            log_file.flush()
        if callable(startup_draw):
            startup_draw(text)
        else:
            panel.status = text
            panel.draw()
    startup_status.progress = lambda current, total, label: panel.transfer_progress(
        int(current), int(total), label)
    renderer = "ANSI fixed rows" if getattr(panel, "ansi", False) else "plain log mode"
    panel.log(f"🖥️ Status renderer: {renderer}; stdout_tty={getattr(panel, 'stdout_tty', False)}; "
              f"stderr_tty={getattr(panel, 'stderr_tty', False)}")
    startup_status("⏳ Preparing the browser session")
    if cached_listing and not args.dry_run:
        cached_clips, cached_studio, cached_category = cached_listing
        selected, duplicates, failed_ids = prepare_selection(ledger, args, cached_clips)
        pending = [] if trust_completed_scan else [clip for clip in selected if not completed_media(clip)]
        if not pending:
            report.update(
                discovery_source="database-cache",
                browser_started=False,
                cached_filelist_fast_path=True,
                studio=cached_studio,
                category=cached_category,
                discovered=len(cached_clips),
                studio_id=(selected[0].studio_id if selected else cached_clips[0].studio_id),
                duplicate_editions=duplicates,
                selected=len(selected),
                failed_queued_last=sum((clip.studio_id, clip.id) in failed_ids for clip in selected),
            )
            panel.log(f"🗃️ Reusing {len(cached_clips)} clips from the completed listing cache; no listing rescan.")
            panel.log('⚡ Portable caught-up history is authoritative; old files may have been moved or removed.'
                      if trust_completed_scan else
                      f"⚡ Cached filelist is complete; no browser startup required ({len(selected)} clips already downloaded).")
            panel.set_total(len(selected), "Studio" if scope.kind == "studio" else "Category")
            for index, clip in enumerate(selected):
                completed = completed_media(clip)
                entry = {"clip_id": clip.id, "url": clip.url, "title": clip.title,
                         "quality": quality_score(clip.raw), "files": completed,
                         "errors": [], "resumed": True, "skipped": "already-complete"}
                report["clips"].append(entry)
                panel.log(f"↩️ [{index + 1}/{len(selected)}] Already complete: {clip.title}")
                panel.advance_total(representative=False)
            report["completed"] = True
            panel.close()
            report["finished"] = datetime.now().isoformat()
            ledger.finish_scope_run(run_history_id, report)
            ensure_database_backup()
            report_path = write_new_json(private_report_path(args.dry_run), report)
            if log_file:
                log_file.write(f"{datetime.now().isoformat(timespec='seconds')} Run report: {report_path}\n")
                log_file.flush()
                log_file.close()
            ledger.close()
            print(f"Run report: {report_path}")
            print(f"Finished: {len(report['clips'])} clips processed; 0 clips with errors.")
            args._run_completed = True
            return 0
    browser = None
    context = None
    page = None
    controls = None
    restart_run = False
    last_browser_url = args.url
    try:
        with sync_playwright() as playwright:
            browser, context = open_browser_context(playwright, args, startup_status)
            try:
                # Persistent contexts normally start with a visible about:blank
                # page. Reusing it keeps the foreground browser tab synchronized
                # with the page that receives the requested listing URL.
                page = run_page(context)
                # One delay history covers browser settling, discovery, and
                # download pacing. Each run starts with its own history.
                shared_gate = SharedPacingGate(
                    ledger.path,
                    getattr(args, "shared_pacing_min", DEFAULT_SHARED_PACING_RANGE[0]),
                    getattr(args, "shared_pacing_max", DEFAULT_SHARED_PACING_RANGE[1]),
                )
                controls = RunControls()

                def control_pump(milliseconds):
                    time.sleep(max(0.0, float(milliseconds)) / 1000)
                    if controls.restart_requested.is_set():
                        report["restart_requested"] = True
                        raise RestartRequested()
                    if not controls.checkpoint(panel, 'current wait'):
                        raise SafeStopRequested()

                pacer = DownloadPacer(panel, pump=control_pump, shared_gate=shared_gate)
                if controls.start():
                    panel.log("⌨️ Controls: P pauses; while paused use P=resume, F=finished, N=next job, Q=stop, Ctrl+R=restart.")
                # Pacing is deliberately independent of the browser driver.
                # A closed/unstable page must not abort an otherwise resumable
                # download merely because the next delay is being displayed.
                cached = cached_listing
                if cached:
                    clips, studio, category = cached
                    report["discovery_source"] = "database-cache"
                    panel.log(f"🗃️ Reusing {len(clips)} clips from the completed listing cache; no listing rescan.")
                else:
                    if not args.headless and scope.kind != "clip":
                        startup_status("🌐 Opening the requested listing in the browser")
                        goto(page, args.url, args.headless, pacer=pacer)
                        last_browser_url = page.url
                    if scope.kind == "clip":
                        startup_status("🌐 Opening the requested clip in the browser")
                        clips, studio, category = discover_single_clip(
                            page, args.url, args, panel, pacer=pacer)
                    else:
                        clips, studio, category = discover(
                            page, args.url, args, panel, pacer=pacer,
                            previous_clips=rescan_previous,
                            previous_scroll_steps=(cache_info or {}).get("scroll_steps"),
                        )
                    ledger.store_discovery(
                        args.url, clips, studio, category,
                        scroll_steps=getattr(args, "_last_discovery_scroll_steps", None),
                    )
                    if rescan_previous and scope.kind != "clip":
                        new_count = getattr(args, "_last_discovery_new_clips", 0)
                        report.update(discovery_source="incremental-rescan", new_clips=new_count,
                                      rescan_stop_reason=getattr(args, "_last_discovery_stop_reason", ""),
                                      rescan_scroll_steps=getattr(args, "_last_discovery_scroll_steps", None))
                        panel.log(f"💾 New-clip scan found {new_count} new clips; merged them with "
                                  f"the {len(rescan_previous)} cached clips.")
                    else:
                        report["discovery_source"] = "single-clip-page" if scope.kind == "clip" else "browser-scrape"
                        if scope.kind == "clip":
                            panel.log("💾 Stored this clip for future resume attempts.")
                        else:
                            panel.log(f"💾 Stored the complete {len(clips)}-clip listing for future resume attempts.")
                selected, duplicates, failed_ids = prepare_selection(ledger, args, clips)
                if rescan_previous and previously_scanned_ids:
                    selected = [clip for clip in selected
                                if (clip.studio_id, clip.id) not in previously_scanned_ids]
                    panel.log(f'🧭 Top-off: {len(selected)} newly discovered clips selected; '
                              f'{len(previously_scanned_ids)} old clip IDs retained in portable history.')
                report.update(studio=studio, category=category, discovered=len(clips),
                              studio_id=(selected[0].studio_id if selected else (clips[0].studio_id if clips else "")),
                              duplicate_editions=duplicates, selected=len(selected),
                              failed_queued_last=sum((clip.studio_id, clip.id) in failed_ids for clip in selected))
                mode = "; retrying failures only" if retry_ids is not None else "; resuming from the job database"
                set_console_title(f"Clips4Sale Downloader v{VERSION} — discovering clips")
                panel.log(f"🌈 Found {len(clips)} listings; skipped {len(duplicates)} duplicate editions; "
                          f"{len(selected)} selected{mode}.")
                panel.log(f"🏷️ Filename prefix: {studio}" + (f" - {category}" if category else ""))
                panel.set_total(len(selected), "Studio" if scope.kind == "studio" else "Category")
                for index, clip in enumerate(selected):
                    if queue_transferred_elsewhere(scope.key):
                        panel.log('↪️ Job transferred to another instance; stopping here with progress saved.')
                        report['safe_stop_requested'] = True
                        break
                    if not controls.checkpoint(panel, "between clips"):
                        if controls.restart_requested.is_set():
                            report["restart_requested"] = True
                            panel.log("🔁 Restart confirmed; restarting from the saved job state.")
                            raise RestartRequested()
                        raise SafeStopRequested()
                    entry = {"clip_id": clip.id, "url": clip.url, "title": clip.title,
                             "quality": quality_score(clip.raw), "files": [], "errors": []}
                    report["clips"].append(entry)
                    set_console_title(f"Clips4Sale Downloader v{VERSION} — downloading {index + 1}/{len(selected)}")
                    panel.log(f"🎬 [{index + 1}/{len(selected)}] {clip.title}")
                    durations = []
                    unknown_duration = False
                    deferred_by_other_run = False
                    video_already_available = False
                    clip_had_error = False
                    ledger.upsert_clip(clip)
                    completed = completed_media(clip)
                    if completed:
                        entry["files"] = completed
                        entry["resumed"] = True
                        entry["skipped"] = "already-complete"
                        entry["assets"] = [{"role": item["role"], "path": item["path"]}
                                            for item in completed]
                        panel.log(f"↩️ Already complete; skipped detail/media discovery for {clip.id}.")
                        errors_so_far = sum(bool(item.get('errors')) for item in report['clips'])
                        panel.log(f"📊 This job: {len(report['clips']) - errors_so_far} successful, {errors_so_far} with errors so far.")
                        panel.advance_total(representative=False)
                        continue
                    try:
                        inspect_error = None
                        browser_reopens = 0
                        for inspect_attempt in range(args.media_retries + 3):
                            try:
                                raw, assets = inspect_clip(page, clip, args, pacer=pacer)
                                inspect_error = None
                                break
                            except SiteBlocked:
                                raise
                            except Exception as exc:
                                if browser_closed_error(exc):
                                    if browser_reopens >= 2:
                                        raise SiteBlocked('Browser repeatedly closed during recovery; stopping with saved progress.') from exc
                                    browser_reopens += 1
                                    panel.log(f'🌐 v{VERSION}: browser closed; reopening and retrying clip {clip.id} '
                                              f'(recovery {browser_reopens}/2).')
                                    close_browser_resources(context, browser, report)
                                    release_profile_lease(getattr(args, '_profile_lease', None))
                                    args._profile_lease = None
                                    browser, context = open_browser_context(playwright, args, startup_status)
                                    page = run_page(context)
                                    continue
                                inspect_error = str(exc)
                                if inspect_attempt - browser_reopens < args.media_retries:
                                    panel.log(f"🔁 Retry {inspect_attempt + 1}/{args.media_retries} inspecting {clip.id}: {exc}")
                                    continue
                                break
                        if inspect_error:
                            raise DownloadError(inspect_error)
                        assets = media_for_download(assets)
                        entry["assets"] = [{"url": m.url, "role": m.role} for m in assets]
                        entry["quality"] = quality_score(raw)
                        file_category = clip_category_name(category, raw)
                        entry["category"] = file_category
                        forbidden = forbidden_category(file_category)
                        if forbidden:
                            entry["skipped"] = "forbidden-category"
                            entry["forbidden_category"] = forbidden
                            panel.log(f"🚫 Skipped forbidden category '{file_category}' ({forbidden}); no media downloaded.")
                            ledger.upsert_clip(clip, file_category, "")
                            continue
                        stem = base_name(output, studio, file_category, clip,
                                         include_category_prefix=getattr(args, "category_prefixes", False))
                        entry["filename_base"] = stem
                        ledger.upsert_clip(clip, file_category, stem)
                        if args.dry_run:
                            panel.log(f"🧪 Would save {len(assets)} media files with base: {stem}")
                        else:
                            with session_for(context, page) as session:
                                for media in assets:
                                    if controls.restart_requested.is_set():
                                        report["restart_requested"] = True
                                        panel.log("🔁 Restart confirmed; no new transfer will be started.")
                                        raise RestartRequested()
                                    output_stem = media_stem(stem, media.role)
                                    expected = output / (output_stem + (_media_extension(media) or ".media"))
                                    if not ledger.claim_media(clip, media, expected):
                                        old = ledger.verified_successful_media(
                                            clip, media, ffprobe, ffmpeg or getattr(args, "ffmpeg", "ffmpeg")
                                        )
                                        if old:
                                            saved = {"path": old["path"], "role": media.role,
                                                     "bytes": old.get("bytes") or Path(old["path"]).stat().st_size}
                                            for key in ("duration", "width", "height", "sha256", "content_hash",
                                                        "verified_at", "mtime_ns", "visual_hashes"):
                                                if old.get(key) is not None:
                                                    saved[key] = old[key]
                                            entry["files"].append(saved)
                                            if (media.role == "preview" or media.role.startswith("preview-gif")) \
                                                    and _media_extension(media) in VIDEO_EXTENSIONS:
                                                video_already_available = True
                                                if old.get("duration"):
                                                    durations.append(float(old["duration"]))
                                            panel.log(f"↩️ Already complete: {Path(saved['path']).name}")
                                        else:
                                            deferred_by_other_run = True
                                            entry.setdefault("deferred", []).append({"url": media.url, "role": media.role})
                                            panel.log(f"⏳ Another run owns: {Path(output_stem).name}")
                                        continue
                                    last_error = None
                                    for attempt in range(args.media_retries + 1):
                                        # Keep the original reservation across retries.
                                        # Re-claiming here mistook our own live claim for
                                        # another worker and used to send Windows Ctrl+C.
                                        try:
                                            panel.log(f"📥 Media attempt {attempt + 1}/{args.media_retries + 1} "
                                                      f"({media.role}, clip {clip.id}): {media.url} "
                                                      f"at {clock_stamp()}")
                                            path = download_media(session, media, output, output_stem, clip.url, panel,
                                                                  video_category=file_category,
                                                                  ffmpeg=ffmpeg, ffprobe=ffprobe, pacer=pacer)
                                            info = verify_saved_file(path, media.role, ffprobe, ffmpeg)
                                            saved = {"path": str(path), "role": media.role, **info}
                                            if path.suffix.lower() in VIDEO_EXTENSIONS:
                                                saved["category"] = file_category
                                                saved["category_tag"] = "genre"
                                                durations.append(float(saved["duration"]))
                                            ledger.record_success(clip, media, saved)
                                            panel.log(f"🔎 Checking duplicate copies for {Path(saved['path']).name}...")
                                            saved = resolve_exact_duplicates(ledger, saved, panel, controls)
                                            entry["files"].append(saved)
                                            panel.log(f"✅ Verified and saved: {Path(saved['path']).name} "
                                                      f"{success_stamp()}")
                                            if not controls.checkpoint(panel, "after media transfer") \
                                                    and controls.restart_requested.is_set():
                                                report["restart_requested"] = True
                                                panel.log("🔁 Current transfer finished; restarting this job now.")
                                                raise RestartRequested()
                                            if path.suffix.lower() in VIDEO_EXTENSIONS:
                                                pacer.video_downloaded()
                                            last_error = None
                                            break
                                        except SiteBlocked as exc:
                                            ledger.record_failure(clip, media, str(exc))
                                            raise
                                        except Exception as exc:
                                            last_error = str(exc)
                                            retrying = attempt < args.media_retries and retryable_media_error(exc)
                                            ledger.record_failure(clip, media, last_error, retrying=retrying)
                                            status = getattr(getattr(exc, "response", None), "status_code", None)
                                            status_text = f"HTTP {status}" if status else type(exc).__name__
                                            entry.setdefault("media_attempt_errors", []).append({
                                                "role": media.role, "url": media.url, "attempt": attempt + 1,
                                                "http_status": status, "error": last_error, "retrying": retrying,
                                            })
                                            panel.log(f"⚠️ Media attempt {attempt + 1}/{args.media_retries + 1} failed "
                                                      f"({media.role}, {status_text}): {media.url} "
                                                      f"at {clock_stamp()}")
                                            if retrying:
                                                panel.log(f"🔁 Retry {attempt + 1}/{args.media_retries} for {output_stem}: {exc}")
                                                continue
                                            break
                                    if last_error:
                                        clip_had_error = True
                                        entry["errors"].append(f"{media.role} {media.url}: {last_error}")
                                        panel.log(f"⚠️ Media error: {last_error}; continuing with remaining media/queue.")
                            if not any(m.role == "preview" or m.role.startswith("preview-gif") for m in assets):
                                entry["errors"].append("No preview video or GIF was exposed for this clip.")
                            if not deferred_by_other_run:
                                panel.log(f"🧾 Finalizing clip {clip.id} in the resume ledger...")
                                clip_complete = ledger.finish_clip(clip, assets)
                                if clip_complete:
                                    panel.log(f"🧹 Checking image variants for clip {clip.id}...")
                                    recycled_variants = resolve_clip_image_variants(
                                        ledger, output, clip, panel, controls
                                    )
                                    if recycled_variants:
                                        entry["recycled_image_variants"] = recycled_variants
                                        recycled_keys = {str(Path(path).resolve()).casefold()
                                                         for path in recycled_variants}
                                        entry["files"] = [item for item in entry["files"]
                                                          if str(Path(item["path"]).resolve()).casefold()
                                                          not in recycled_keys]
                    except SiteBlocked:
                        raise
                    except Exception as exc:
                        clip_had_error = True
                        entry["errors"].append(str(exc))
                        ledger.mark_clip_failed(clip, str(exc))
                        panel.log(f"⚠️ Clip error: {exc}")
                    finally:
                        errors_so_far = sum(bool(item.get('errors')) for item in report['clips'])
                        skipped_so_far = sum(item.get('skipped') == 'forbidden-category' for item in report['clips'])
                        panel.log(f"📊 This job: {len(report['clips']) - errors_so_far - skipped_so_far} successful, "
                                  f"{errors_so_far} with errors, {skipped_so_far} forbidden skips so far.")
                        panel.advance_total()
                    if controls.restart_requested.is_set():
                        report["restart_requested"] = True
                        panel.log("🔁 Restart confirmed; restarting before the next wait or clip.")
                        raise RestartRequested()
                    if index + 1 < len(selected):
                        # Probe the actual saved preview, never the paid clip's advertised duration.
                        seconds = inter_clip_wait(video_already_available, deferred_by_other_run,
                                                  durations, unknown_duration, args, clip_had_error)
                        entry["wait_seconds"] = seconds
                        if seconds > 0:
                            panel.log(f"⏱️ Scheduling the next-clip pause ({seconds:.2f}s)...")
                            if clip_had_error:
                                reason = "failed media; continuing queue"
                            elif deferred_by_other_run:
                                reason = "media owned by another active run"
                            elif durations:
                                reason = "measured preview duration"
                            else:
                                reason = "unknown preview duration"
                            def record_wait(actual_seconds):
                                entry["wait_seconds"] = actual_seconds
                                panel.log(f"⏳ Waiting {actual_seconds:.2f}s before the next clip ({reason}).")

                            bounds = (REUSED_VIDEO_PAUSE_RANGE if not args.dry_run
                                      and (clip_had_error or deferred_by_other_run) else None)
                            pacer.pause(seconds, bounds=bounds, on_scheduled=record_wait)
                report["completed"] = not report.get("safe_stop_requested", False)
            except (KeyboardInterrupt, EOFError):
                # Release the terminal immediately, before browser/profile
                # cleanup can wait. The outer finally can safely close again.
                panel.close()
                raise
            finally:
                if controls is not None:
                    controls.close()
                if page is not None:
                    try:
                        current_url = page.url
                        if str(current_url).startswith(("http://", "https://")):
                            last_browser_url = current_url
                    except Exception:
                        pass
                close_browser_resources(context, browser, report)
                if not args.no_persistent_login and getattr(args, "_profile_actual", None):
                    preferred = (Path(args.profile_dir).expanduser().resolve()
                                 if args.profile_dir else DEFAULT_PROFILE_DIR)
                    preserve_login_snapshot(preferred, Path(args._profile_actual), startup_status)
                release_profile_lease(getattr(args, "_profile_lease", None))
                if report.get("restart_requested"):
                    report["browser_left_open"] = {
                        "left_open": False, "reason": "job restart uses the released persistent profile"
                    }
                else:
                    leave_browser_open(args, last_browser_url, report, panel)
    except SafeStopRequested:
        if controls is not None and controls.finish_requested.is_set():
            report['manual_caught_up'] = True
            report['completed'] = True
            report['caught_up_at'] = datetime.now().isoformat(timespec='seconds')
            print(terminal_text('✅ Marked this job caught up; the date is saved in private history.'))
        else:
            report['safe_stop_requested'] = True
            report['skip_requested'] = bool(controls and controls.skip_requested.is_set())
            print(terminal_text('⏭️ Skipping to the next job; this one stays resumable.' if report['skip_requested']
                                else '🛑 Stopped safely; this job stays resumable.'))
    except RestartRequested:
        restart_run = True
        report["completed"] = False
        report["restart_requested"] = True
    except BaseException as exc:
        report["completed"] = False
        if isinstance(exc, KeyboardInterrupt):
            interruption = "Interrupted by SIGINT/Ctrl+C (signal source is not known)"
        elif isinstance(exc, SystemExit):
            interruption = f"Downloader exited during the run with status {exc.code!r}"
        else:
            interruption = str(exc) or type(exc).__name__
        trace = traceback.format_exc()
        report["errors"].append(interruption)
        report["exception_traceback"] = trace
        if log_file:
            log_file.write(f"{datetime.now().isoformat(timespec='seconds')} ❌ {interruption}\n")
            log_file.write(trace)
            if not trace.endswith("\n"):
                log_file.write("\n")
            log_file.flush()
        raise
    finally:
        panel.close()
        report["finished"] = datetime.now().isoformat()
        ledger.finish_scope_run(run_history_id, report)
        unregister_active_run(run_history_id)
        ensure_database_backup()
        report_path = write_new_json(private_report_path(args.dry_run), report)
        if log_file:
            log_file.write(f"{datetime.now().isoformat(timespec='seconds')} Run report: {report_path}\n")
            log_file.flush()
            log_file.close()
        ledger.close()
        print(f"Run report: {report_path}")
    if restart_run:
        print("Restart requested; relaunching the same job.")
        return RESTART_EXIT_CODE
    failures = sum(bool(c["errors"]) for c in report["clips"])
    print(f"Finished: {len(report['clips'])} clips processed; {failures} clips with errors.")
    known_count = sum(c.get('skipped') == 'already-complete' or bool(c.get('resumed')) for c in report['clips'])
    skipped_count = sum(bool(c.get('skipped')) and c.get('skipped') != 'already-complete' for c in report['clips'])
    new_count = sum(bool(c.get('files')) and not c.get('resumed') and not c.get('errors') for c in report['clips'])
    print(terminal_text(f"📊 {report.get('studio') or scope.description}: {new_count} new, {known_count} known, "
                        f"{skipped_count} skipped, {failures} failures. Report: {report_path}"))
    try:
        args._run_completed = bool(report.get('completed')) and not report.get('manual_caught_up')
        args._manual_caught_up = bool(report.get('manual_caught_up'))
        args._skip_requested = bool(report.get('skip_requested'))
        args._completed_studio = report.get("studio", "")
        args._completed_category = report.get("category", "")
        args._completed_processed = len(report.get("clips") or [])
        args._completed_errors = failures
        args._completed_total = report.get("selected") or args._completed_processed
    except Exception:
        pass
    return 0 if report.get('manual_caught_up') or report.get('skip_requested') else (1 if failures else 0)


def positive_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("must be a finite number greater than zero")
    return number


def nonnegative_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise argparse.ArgumentTypeError("must be a finite number greater than or equal to zero")
    return number


def positive_int(value: str) -> int:
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def parser(config: dict | None = None) -> argparse.ArgumentParser:
    config = _merged_config(config or {})
    shared = config.get("shared_pacing") or {}
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    p.add_argument("--doctor", action="store_true",
                   help="Run the portable installation/database health check now and exit")
    p.add_argument('--backup', action='store_true', help='Create a portable config and private-history backup')
    p.add_argument('--restore-backup', type=Path, metavar='ARCHIVE',
                   help='Restore a backup into an empty installation folder selected with --output')
    p.add_argument("--kill-browsers", action="store_true",
                   help="List and optionally kill only browser processes recorded by this downloader")
    p.add_argument('--kill-redundant-videos', action='store_true',
                   help='Review local filename quality editions recursively; confirm each Recycle Bin removal')
    p.add_argument("--history", nargs="?", const=20, type=positive_int, metavar="N",
                   help="Show the most recent N runs and exit (default: 20)")
    p.add_argument('--jobs', action='store_true',
                   help='Count all pending/resumable jobs by type and status; optionally list them compactly')
    p.add_argument("--resume", action="store_true",
                   help="Choose an incomplete job from portable history and resume it")
    p.add_argument("--enqueue", "--queue", "--job", "--addjob", "--later", "--add",
                   dest="enqueue", action="store_true",
                   help="Add this URL to the durable job list without downloading it")
    p.add_argument("url", nargs="?", help="Clips4Sale, FetLife, or Twitter/X profile/media/post URL")
    p.add_argument("extra_urls", nargs="*", metavar="URL", help="Additional URLs when using --later / --enqueue")
    p.add_argument("--output", type=Path, help="Add this destination to the mandatory numbered menu")
    p.add_argument("--confirmed-output", dest="confirmed_output", type=Path, help=argparse.SUPPRESS)
    p.add_argument("--retry-failures", "--rerun-failures", type=Path, metavar="REPORT_OR_DB",
                   help="Re-run only clips recorded as failed in a prior JSON report or clips4sale.db")
    p.add_argument("--studio-name", help="Override the studio filename prefix")
    p.add_argument("--category-name", help="Override the category filename prefix")
    p.add_argument("--category-prefixes", action="store_true",
                   help="Opt in to sortable abbreviations such as 'sph -' in filenames (off by default)")
    p.add_argument("--browser", choices=("chrome", "msedge", "chromium"),
                   default=config.get("browser", "chrome"))
    p.add_argument('--shared-browser', action=argparse.BooleanOptionalAction,
                   default=config.get('shared_browser', True),
                   help='Share downloader-owned browser windows across instances, at most ten tabs per browser')
    p.add_argument("--profile-dir", type=Path,
                   help=r"Reusable browser profile directory (default: %%APPDATA%%\Clips4SaleDownloader\browser-profile)")
    p.add_argument("--no-persistent-login", action="store_true",
                   help="Use an isolated browser session; login will not be retained")
    p.add_argument("--headless", action="store_true", help="Hide browser; cannot interact with site prompts")
    p.add_argument("--pause-before-scrape", action="store_true",
                   help="Wait for Enter before scanning (optional manual login/site-overlay setup)")
    p.add_argument("--close-browser-on-exit", action="store_true",
                   help="Close the headed browser when the job ends instead of leaving it open at its last page")
    p.add_argument("--dry-run", action="store_true", help="Discover clips/media and write a plan; save no media")
    p.add_argument("--max-clips", type=positive_int, help="Limit selected downloads AFTER full discovery/deduplication")
    p.add_argument("--scroll-delay", type=positive_float, default=float(config.get("scroll_delay", 2.0)),
                   help="Seconds between scrolls")
    p.add_argument("--stable-rounds", type=positive_int, default=int(config.get("stable_rounds", 8)),
                   help="Quiet bottom checks before completion")
    p.add_argument("--max-scrolls", type=positive_int, default=int(config.get("max_scrolls", 2000)),
                   help="Abort if discovery exceeds this limit")
    p.add_argument("--page-delay", type=positive_float, default=float(config.get("page_delay", 2.0)),
                   help="Seconds to settle each clip page")
    p.add_argument("--fallback-wait", type=positive_float, default=float(config.get("fallback_wait", 30.0)),
                   help="Wait when preview duration is unavailable")
    p.add_argument("--media-retries", "--retries", type=positive_int,
                   default=int(config.get("media_retries", DEFAULT_MEDIA_RETRIES)),
                   help="Additional attempts for each failed media item (default: 1)")
    p.add_argument("--shared-pacing-min", type=nonnegative_float,
                   default=float(shared.get("minimum_seconds", DEFAULT_SHARED_PACING_RANGE[0])),
                   help="Minimum gap shared by simultaneous downloader processes")
    p.add_argument("--shared-pacing-max", type=nonnegative_float,
                   default=float(shared.get("maximum_seconds", DEFAULT_SHARED_PACING_RANGE[1])),
                   help="Maximum gap shared by simultaneous downloader processes")
    p.add_argument("--clean-old-variants", action="store_true",
                   help="Preview old lower-resolution still variants and offer to recycle only redundant copies")
    p.add_argument("--refresh-listing", action="store_true",
                   help="Check for new clips using the cached listing's previous boundary")
    p.add_argument("--rescan-known-streak", type=positive_int,
                   default=int(config.get("rescan_known_streak", RESCAN_KNOWN_STREAK)),
                   help="Consecutive cached clips needed to end a newest-first rescan")
    p.add_argument("--fresh", action="store_true",
                   help="Do not describe this invocation as a resume; existing successful DB items are still protected")
    p.add_argument("--no-completion-notification", action="store_true",
                   default=not bool(config.get("completion_notification", True)),
                   help="Legacy option; completion is always reported in the console")
    p.add_argument("--ffprobe", default="ffprobe", help="ffprobe command or absolute executable path")
    p.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg command or absolute path for lossless category tagging")
    return p


def restart_current_process(argv, output: Path) -> int:
    """Replace this process with the same job while retaining its chosen destination."""
    original_args = list(sys.argv[1:] if argv is None else argv)
    os.environ[RESTART_OUTPUT_ENV] = str(output.expanduser().resolve())
    command = [sys.executable, "-B", str(Path(__file__).resolve()),
               *(str(argument) for argument in original_args)]
    print(terminal_text(f"🔁 Restarting with the same destination: {output}"), flush=True)
    sys.stdout.flush()
    sys.stderr.flush()
    try:
        os.execv(sys.executable, command)
    except OSError as exc:
        raise DownloadError(f"Could not restart the downloader: {exc}") from exc
    return RESTART_EXIT_CODE


_MAIN_DEPTH = 0
_FINISHED_REVIEW_DESTINATIONS = {}


def review_finished_destinations() -> int:
    """Review each actual destination once after the outermost queue finishes."""
    destinations = list(_FINISHED_REVIEW_DESTINATIONS.items())
    _FINISHED_REVIEW_DESTINATIONS.clear()
    for folder, (ffprobe, ffmpeg) in destinations:
        print(terminal_text(f'\n🧹 v{VERSION}: all jobs finished; reviewing redundant quality editions.'))
        set_console_title(f'Clips4Sale Downloader v{VERSION} — final quality review')
        try:
            kill_redundant_videos(folder, ffprobe, ffmpeg)
        except (KeyboardInterrupt, EOFError):
            print('\nQuality review cancelled; completed downloads are preserved.')
            return 130
        except Exception as exc:
            print(terminal_text(f'⚠️ Quality review failed for {folder}: {exc}'), file=sys.stderr)
            return 1
    return 0


def main(argv=None) -> int:
    global _MAIN_DEPTH, _QUEUE_CLAIMED
    _MAIN_DEPTH += 1
    try:
        status = _main_impl(argv)
        if _MAIN_DEPTH == 1 and status in (0, 1):
            had_review = bool(_FINISHED_REVIEW_DESTINATIONS)
            review_status = review_finished_destinations()
            status = max(status, review_status)
            if had_review:
                set_console_title(f'Clips4Sale Downloader v{VERSION} — finished')
        return status
    finally:
        _MAIN_DEPTH -= 1
        if _MAIN_DEPTH == 0:
            _FINISHED_REVIEW_DESTINATIONS.clear()
            if _QUEUE_CLAIMED:
                connection = queue_connection()
                try:
                    with connection:
                        connection.execute("UPDATE owners SET state='released' WHERE token=?", (_QUEUE_TOKEN,))
                finally:
                    connection.close()
                _QUEUE_CLAIMED = False
            for lease in list(_QUEUE_LEASES.values()):
                release_profile_lease(lease)
            _QUEUE_LEASES.clear()


def print_account_summary(site: str, args, report: dict) -> None:
    """Save the account run's error details and report item totals."""
    metrics = getattr(args, f'_{site}_metrics', None)
    if metrics is None:
        return
    failures = list(metrics['failures'])
    failures.extend({'url': args.url, 'reason': str(error)} for error in report.get('errors', []))
    try:
        path = write_new_json(private_report_path(False), {
            'site': site, 'url': args.url, 'account': report.get('studio'),
            'category': report.get('category'), 'finished': datetime.now().isoformat(),
            'new': metrics['new'], 'known': metrics['known'], 'skipped': metrics['skipped'],
            'failures': failures,
        })
    except (OSError, TypeError, ValueError) as exc:
        path = f'not saved ({exc})'
    print(terminal_text(f"📊 {site.title()} • {report.get('studio')}: {metrics['new']} new, "
                        f"{metrics['known']} known, {metrics['skipped']} skipped, "
                        f"{len(failures)} failures. Report: {path}"))


def run_fetlife_job(args) -> int:
    """Persist each FetLife job outcome in the portable private run history."""
    from modes import fetlife
    scope = fetlife_scope(args.url)
    if not claim_queue_job(scope.key):
        raise DownloadError('This FetLife job belongs to another instance. Transfer it in the resume menu.')
    ledger = DownloadDatabase(PRIVATE_DATABASE_PATH)
    run_id = None
    result = None
    failure = None
    try:
        args._fetlife_prior_completed = bool(ledger.completed_fetlife_activity(args.url))
        run_id = ledger.start_scope_run(scope, args.url, fetlife.account_library_root())
        register_active_run(scope.key, run_id)
        ledger.supersede_prior_runs(scope, run_id)
        try:
            result = fetlife.run(args, sys.modules[__name__])
            return result
        except BaseException as exc:
            failure = exc
            raise
    finally:
        if run_id is not None:
            report = {
                'studio': getattr(args, '_fetlife_user', None) or urlsplit(args.url).path.strip('/').split('/')[0],
                'category': getattr(args, '_fetlife_category', None) or 'All Media',
                'discovered': getattr(args, '_fetlife_total_found', None),
                'selected': getattr(args, '_fetlife_checked', None),
                'error_count': getattr(args, '_fetlife_total_errors', 0) or (1 if result == 1 or failure else 0),
                'completed': result in {0, 1} and not getattr(args, '_fetlife_stopped', False),
                'safe_stop_requested': bool(getattr(args, '_fetlife_stopped', False)),
                'manual_caught_up': bool(getattr(args, '_fetlife_manual_caught_up', False)),
                'errors': ([f'Interrupted: {type(failure).__name__}: {failure}'] if failure else []),
            }
            ledger.finish_scope_run(run_id, report)
            print_account_summary('fetlife', args, report)
            unregister_active_run(run_id)
            if report['completed'] or report['manual_caught_up']:
                print(terminal_text(f"✅ FetLife caught up as of {datetime.now().strftime('%Y-%m-%d %I:%M%p')}; "
                                    f"saved in {PRIVATE_DATABASE_PATH}."))
        ledger.close()
        release_queued_job({'scope_key': scope.key})


def run_twitter_job(args) -> int:
    """Run X media discovery with a portable completion date and resumable queue entry."""
    from modes import twitter, fetlife
    scope = twitter_scope(args.url)
    if not claim_queue_job(scope.key):
        raise DownloadError('This Twitter/X job belongs to another instance. Transfer it in the resume menu.')
    ledger = DownloadDatabase(PRIVATE_DATABASE_PATH)
    run_id = None
    result = None
    failure = None
    try:
        args._twitter_prior_completed = bool(ledger.completed_twitter_activity(args.url))
        run_id = ledger.start_scope_run(scope, args.url, fetlife.account_library_root())
        register_active_run(scope.key, run_id)
        ledger.supersede_prior_runs(scope, run_id)
        try:
            result = twitter.run(args, sys.modules[__name__])
            return result
        except BaseException as exc:
            failure = exc
            raise
    finally:
        if run_id is not None:
            report = {
                'studio': getattr(args, '_twitter_handle', None) or urlsplit(args.url).path.strip('/').split('/')[0],
                'category': getattr(args, '_twitter_category', None) or 'All Media',
                'discovered': getattr(args, '_twitter_total_found', None),
                'selected': getattr(args, '_twitter_checked', None),
                'error_count': getattr(args, '_twitter_errors', 0) or (1 if result == 1 or failure else 0),
                'completed': result in {0, 1} and not getattr(args, '_twitter_stopped', False),
                'dry_run': bool(args.dry_run),
                'safe_stop_requested': bool(getattr(args, '_twitter_stopped', False)),
                'manual_caught_up': bool(getattr(args, '_twitter_manual_caught_up', False)),
                'errors': ([f'Interrupted: {type(failure).__name__}: {failure}'] if failure else []),
            }
            ledger.finish_scope_run(run_id, report)
            print_account_summary('twitter', args, report)
            unregister_active_run(run_id)
            if report['completed'] or report['manual_caught_up']:
                print(terminal_text(f"✅ Twitter/X caught up as of {datetime.now().strftime('%Y-%m-%d %I:%M%p')}; "
                                    f"saved in {PRIVATE_DATABASE_PATH}."))
        ledger.close()
        release_queued_job({'scope_key': scope.key})


def _main_impl(argv=None) -> int:
    config = load_config(create=False)
    p = parser(config)
    args = p.parse_args(argv)
    if args.backup or args.restore_backup:
        from modes.portable_backup import create_backup, restore_backup
        try:
            if args.backup:
                target = create_backup(TOOL_ROOT, HISTORY_ROOT, args.output or PRIVATE_ROOT / 'backups')
                print(terminal_text(f'🛟 Verified portable backup: {target}'))
            else:
                if not args.output:
                    p.error('--restore-backup requires --output with a new or empty installation folder')
                count = restore_backup(args.restore_backup, args.output.expanduser().resolve())
                print(terminal_text(f'✅ Restored {count} files into {args.output}'))
            return 0
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            print(terminal_text(f'⚠️ Backup/restore failed: {exc}'), file=sys.stderr)
            return 1
    if not args.enqueue and args.extra_urls:
        p.error("Multiple URLs require --later / --enqueue.")
    if args.jobs:
        if args.url or args.enqueue:
            p.error('--jobs cannot be combined with a URL or --later.')
        try:
            return print_jobs_summary()
        except (OSError, sqlite3.Error) as exc:
            print(f'Could not read jobs: {exc}', file=sys.stderr)
            return 1
    config = load_config(create=True)
    configured_prefixes = config.get("category_prefixes")
    if isinstance(configured_prefixes, dict):
        CATEGORY_PREFIXES.clear()
        CATEGORY_PREFIXES.update({str(key): str(value) for key, value in configured_prefixes.items()})
    # clairecjs_utils.claire_console installs a SIGINT handler that calls
    # sys.exit(0). Restore Python's normal handler so Ctrl+C is reported as a
    # real KeyboardInterrupt and the resumable-run report is unambiguous.
    restore_default_sigint_handler()
    set_console_title(f"Clips4Sale Downloader v{VERSION} — starting")
    print(terminal_text(f"🌈 Clips4Sale preview downloader v{VERSION}"))
    print(terminal_text(f"⚙️ Portable config: {CONFIG_PATH}"))
    print(terminal_text(f"🔐 Portable history: {PRIVATE_DATABASE_PATH}"))
    if _MAIN_DEPTH == 1 and sys.stdin.isatty() and not (args.enqueue or args.doctor or args.kill_browsers or args.history is not None):
        from modes import fetlife
        doctor_panel = ProgressPanel()
        doctor_controls = RunControls(allow_restart=False)
        doctor_controls.start()
        try:
            fetlife.daily_filename_doctor(sys.modules[__name__], doctor_panel, doctor_controls)
        finally:
            doctor_controls.close()
            doctor_panel.close()
    review_today = datetime.now().date().isoformat() != str(config.get('startup_folder_review_date') or '')
    if _MAIN_DEPTH == 1 and sys.stdin.isatty() and not (args.doctor or args.kill_browsers or args.history is not None):
        if review_today:
            config['startup_folder_review_date'] = datetime.now().date().isoformat()
            try:
                save_config(config)
            except OSError as exc:
                print(terminal_text(f'⚠️ Could not save daily folder review date: {exc}'), file=sys.stderr)
        try:
            from modes import fetlife
            if review_today:
                print(terminal_text('🔎 Checking known preview folders for misplaced FetLife downloads...'), flush=True)
                sources = [DEFAULT_DESTINATION, Path(r'T:\new\p\clips4sale_previews')]
                if PRIVATE_DATABASE_PATH.is_file():
                    connection = sqlite3.connect(PRIVATE_DATABASE_PATH.resolve().as_uri() + '?mode=ro', uri=True, timeout=2)
                    try:
                        sources.extend(Path(row[0]) for row in connection.execute(
                            "SELECT DISTINCT destination FROM run_history WHERE destination IS NOT NULL AND lower(destination) LIKE '%clips4sale_previews%'") if row[0])
                    finally:
                        connection.close()
                def relocation_progress(scanned, total, path):
                    print(terminal_text(f'🔎 FetLife folder scan: {scanned} directories checked; '
                                        f'{Path(path).name or path}'), flush=True)
                fetlife.review_misplaced_downloads(sources, HISTORY_ROOT / 'fetlife-downloads.jsonl',
                                                   progress=relocation_progress)
        except (OSError, sqlite3.Error, ImportError) as exc:
            print(terminal_text(f'⚠️ FetLife file review skipped: {exc}'), file=sys.stderr)
        try:
            from modes.organize import existing_roots, review_clips4sale_moves
            if PRIVATE_DATABASE_PATH.is_file():
                connection = sqlite3.connect(str(PRIVATE_DATABASE_PATH), timeout=5, isolation_level=None)
                connection.row_factory = sqlite3.Row
                try:
                    roots = existing_roots(connection, [DEFAULT_DESTINATION, Path(r'T:\new\p\clips4sale_previews')])
                    if review_today:
                        review_clips4sale_moves(connection, roots, safe_filename)
                    else:
                        rows = list(connection.execute(
                            "SELECT path FROM media WHERE status='success' AND path IS NOT NULL"))
                        count = 0
                        from clairecjs_utils.claire_progressbar import RainbowTqdm
                        progress = RainbowTqdm(total=len(rows), desc='🔎 Tracked Clips4Sale files', unit='file')
                        for index, row in enumerate(rows, 1):
                            path = Path(row[0])
                            if path.is_file() and any(path.parent == root or root in path.parents for root in roots):
                                count += 1
                            progress.update(1)
                        progress.close()
                        percentage = (100 * count / len(rows)) if rows else 0
                        print(terminal_text(f'📦 {count} tracked Clips4Sale media file(s) present '
                                            f'({percentage:.1f}%).'), flush=True)
                finally:
                    connection.close()
        except (OSError, sqlite3.Error, ImportError, ValueError, EOFError) as exc:
            print(terminal_text(f'⚠️ Clips4Sale folder review skipped: {exc}'), file=sys.stderr)
    try:
        cleanup_parent = ((Path(args.profile_dir).expanduser().resolve().parent)
                          if args.profile_dir else DEFAULT_PROFILE_DIR.parent)
        cleanup_browser_profile_runs(
            config,
            root=cleanup_parent / PROFILE_FALLBACK_ROOT,
            state_path=cleanup_parent / PROFILE_CLEANUP_STATE,
        )
    except Exception as exc:
        # Housekeeping must never block a download. Most importantly, failure
        # never falls back to permanent deletion.
        print(terminal_text(f"⚠️ Browser-profile housekeeping skipped: {exc}"),
              file=sys.stderr, flush=True)
    if args.doctor:
        try:
            summary = run_doctor(config, args, Path.cwd().resolve(), force=True)
            return 0 if summary.get("ok") else 1
        except Exception as exc:
            print(f"Doctor failed: {exc}", file=sys.stderr)
            return 1
    if args.kill_browsers:
        return kill_tracked_browsers()
    if args.kill_redundant_videos:
        ffprobe, ffmpeg = shutil.which(args.ffprobe), shutil.which(args.ffmpeg)
        if not ffprobe or not ffmpeg:
            p.error('Local redundancy review requires ffprobe and ffmpeg.')
        folder = select_destination(args.output)
        return kill_redundant_videos(folder, ffprobe, ffmpeg)
    if args.history is not None:
        try:
            print_history(args.history)
            return 0
        except Exception as exc:
            print(f"Error reading history: {exc}", file=sys.stderr)
            return 1
    if args.enqueue:
        if not args.url:
            p.error("--enqueue requires a Clips4Sale, FetLife, or Twitter/X URL")
        try:
            # Windows command shells may pass pasted non-breaking spaces as
            # part of one argument rather than splitting the URLs.
            urls = [url for argument in [args.url, *args.extra_urls]
                    for word in argument.split()
                    for url in re.split(r'(?=https?://)', word, flags=re.I) if url]
            prepared = []
            seen = set()
            for url in urls:
                parsed = urlsplit(url)
                if parsed.scheme != 'https' or parsed.hostname not in {
                    'fetlife.com', 'www.fetlife.com', 'clips4sale.com', 'www.clips4sale.com',
                    'x.com', 'www.x.com', 'twitter.com', 'www.twitter.com'
                }:
                    raise DownloadError(f'Unsupported or invalid HTTPS URL: {url}')
                if parsed.hostname in {'fetlife.com', 'www.fetlife.com'}:
                    from modes import fetlife
                    fetlife.account_url_parts(url)
                    identity = (parsed.path.rstrip('/') or '/').casefold()
                    scope = fetlife_scope(url)
                    dedup_key = 'fetlife:' + identity
                elif parsed.hostname in {'x.com', 'www.x.com', 'twitter.com', 'www.twitter.com'}:
                    from modes import twitter
                    scope = twitter_scope(url)
                    dedup_key = twitter.identity(url)
                else:
                    scope = listing_scope(url)
                    dedup_key = scope.key
                if dedup_key in seen:
                    print(terminal_text(f'↪️ Duplicate URL in this batch skipped: {url}'))
                    continue
                seen.add(dedup_key)
                prepared.append((scope, url))
            destination = (args.output or DEFAULT_DESTINATION).expanduser().resolve()
            ledger = DownloadDatabase(PRIVATE_DATABASE_PATH)
            try:
                fetlife_records = None
                queued = 0
                for scope, url in prepared:
                    if scope.studio_id == 'fetlife':
                        from modes import fetlife
                        completed = ledger.completed_fetlife_activity(url)
                        if completed:
                            print(terminal_text(f"🔎 FetLife job caught up on "
                                                f"{completed.get('finished_at') or completed.get('started_at')}; "
                                                "saved files may have been moved or removed."))
                            if not sys.stdin.isatty() or input('Queue a new scan anyway? [y/N]: ').strip().casefold() not in {'y', 'yes'}:
                                continue
                        else:
                            if fetlife_records is None:
                                fetlife_records = fetlife.read_history(HISTORY_ROOT / 'fetlife-downloads.jsonl')
                            user = urlsplit(url).path.strip('/').split('/')[0].casefold()
                            count = sum(1 for record in fetlife_records.values()
                                        if str(record.get('key', '')).casefold().startswith(user + ':'))
                            if count:
                                print(terminal_text(f'🔎 {user}: {count} saved item(s) already recorded in FetLife history.'))
                                if not sys.stdin.isatty() or input('Queue another scan anyway? [y/N]: ').strip().casefold() not in {'y', 'yes'}:
                                    continue
                    elif scope.studio_id == 'twitter':
                        completed = ledger.completed_twitter_activity(url)
                        if completed:
                            print(terminal_text(f"🔎 Twitter/X job caught up on "
                                                f"{completed.get('finished_at') or completed.get('started_at')}; "
                                                "saved files may have been moved or removed."))
                            if not sys.stdin.isatty() or input('Queue a new scan anyway? [y/N]: ').strip().casefold() not in {'y', 'yes'}:
                                continue
                    else:
                        completed = ledger.completed_scope_activity(scope)
                        if completed:
                            label = completed.get('studio') or f"Studio {scope.studio_id}"
                            print(terminal_text(f"🔎 {label}: caught up on "
                                                f"{completed.get('finished_at') or completed.get('started_at')}; "
                                                "saved files may have been moved or removed."))
                            if not sys.stdin.isatty() or input('Queue a new scan anyway? [y/N]: ').strip().casefold() not in {'y', 'yes'}:
                                continue
                    run_id = ledger.enqueue_scope_run(scope, url, destination)
                    print(terminal_text(f"📌 Queued job {run_id[:12]} for later: {url}"))
                    queued += 1
            finally:
                ledger.close()
            print(terminal_text(f"✅ Queued {queued} job(s)."))
            print(terminal_text(f"📁 Save folder when run: {destination}"))
            return 0
        except Exception as exc:
            print(f"Could not queue job: {exc}", file=sys.stderr)
            return 1
    if args.url and urlsplit(args.url).hostname in {'x.com', 'www.x.com', 'twitter.com', 'www.twitter.com'}:
        try:
            set_console_title(f'Twitter/X Downloader v{VERSION} — starting')
            result = run_twitter_job(args)
            set_console_title(f'Twitter/X Downloader v{VERSION} — finished')
            return result
        except (KeyboardInterrupt, EOFError):
            print('\nTwitter/X run interrupted; verified downloads remain saved.', file=sys.stderr)
            return 130
        except Exception as exc:
            print(f'Twitter/X run stopped: {exc}', file=sys.stderr)
            return 1
    if args.url and urlsplit(args.url).hostname in {"fetlife.com", "www.fetlife.com"}:
        from modes import fetlife
        try:
            set_console_title(f"FetLife Downloader v{VERSION} — starting")
            result = run_fetlife_job(args)
            set_console_title(f"FetLife Downloader v{VERSION} — finished")
            return result
        except (KeyboardInterrupt, EOFError):
            print("\nFetLife run interrupted; verified downloads remain saved.", file=sys.stderr)
            return 130
        except Exception as exc:
            print(f"FetLife run stopped: {exc}", file=sys.stderr)
            return 1
    if args.resume or not args.url:
        selected_runs = choose_resumable_run()
        if selected_runs is None:
            if args.resume:
                return 0
            p.error("Provide a listing URL, or use --resume to choose an incomplete job.")
        if len(selected_runs) > 1:
            batch_destination = select_destination(args.confirmed_output or args.output or
                                                   (Path(selected_runs[0]["destination"]) if selected_runs[0].get("destination") else None))
            original = list(sys.argv[1:] if argv is None else argv)
            original = [item for item in original if item not in {"--resume", "--confirmed-output"}]
            statuses = []
            for selected_run in selected_runs:
                if queue_transferred_elsewhere(selected_run['scope_key']):
                    print(terminal_text(f"↪️ Skipping transferred job: {selected_run['listing_url']}"))
                    release_queued_job(selected_run)
                    continue
                job_args = list(original)
                job_args.extend(["--confirmed-output", str(batch_destination)])
                job_args.append(selected_run["listing_url"])
                print(terminal_text(f"\n🔁 Resuming selected job: {selected_run['listing_url']}"))
                set_console_title(f"Clips4Sale Downloader v{VERSION} — resuming {selected_run.get('studio') or selected_run.get('studio_id', '')}")
                try:
                    statuses.append(main(job_args))
                finally:
                    release_queued_job(selected_run)
            return max(statuses, default=0)
        selected_run = selected_runs[0]
        args.url = selected_run["listing_url"]
        if args.output is None and selected_run.get("destination"):
            args.output = Path(selected_run["destination"])
        print(terminal_text(f"🔁 Resuming: {args.url}"))
        if urlsplit(args.url).hostname in {'x.com', 'www.x.com', 'twitter.com', 'www.twitter.com'}:
            try:
                set_console_title(f'Twitter/X Downloader v{VERSION} — resuming')
                return run_twitter_job(args)
            except (KeyboardInterrupt, EOFError):
                print('\nTwitter/X resume interrupted; verified downloads remain saved.', file=sys.stderr)
                return 130
            except Exception as exc:
                print(f'Twitter/X resume stopped: {exc}', file=sys.stderr)
                return 1
        if urlsplit(args.url).hostname in {"fetlife.com", "www.fetlife.com"}:
            from modes import fetlife
            try:
                set_console_title(f"FetLife Downloader v{VERSION} — resuming")
                return run_fetlife_job(args)
            except (KeyboardInterrupt, EOFError):
                print("\nFetLife resume interrupted; verified downloads remain saved.", file=sys.stderr)
                return 130
            except Exception as exc:
                print(f"FetLife resume stopped: {exc}", file=sys.stderr)
                return 1
    retry_destination = None
    if args.retry_failures:
        try:
            retry_ids, retry_url, retry_destination = retry_ids_from_source(args.retry_failures)
            args._retry_clip_keys = retry_ids
            if not args.url:
                args.url = retry_url
            if args.output is None and retry_destination:
                args.output = retry_destination
        except DownloadError as exc:
            p.error(str(exc))
    if not args.url:
        p.error("Provide a listing URL, or use --resume / --retry-failures to recover a previous job.")
    parsed = urlsplit(args.url)
    if (parsed.scheme != "https" or parsed.hostname not in ("clips4sale.com", "www.clips4sale.com")
            or not re.search(r"/studio/\d+", parsed.path)):
        p.error("Provide an HTTPS Clips4Sale studio/category listing or individual clip URL.")
    try:
        if args.shared_pacing_max < args.shared_pacing_min:
            raise DownloadError("--shared-pacing-max must be greater than or equal to --shared-pacing-min")
        ffprobe = shutil.which(args.ffprobe)
        restarted_output = os.environ.pop(RESTART_OUTPUT_ENV, "").strip()
        output = Path(restarted_output).expanduser().resolve() if restarted_output else None
        if output is not None and output.is_dir():
            print(terminal_text(f"🔁 Restarted job is reusing its confirmed destination: {output}"))
        else:
            if restarted_output:
                print(terminal_text(f"⚠️ Restart destination is unavailable: {restarted_output}"), file=sys.stderr)
            output = (args.confirmed_output.expanduser().resolve()
                      if args.confirmed_output else select_destination(args.output))
            output.mkdir(parents=True, exist_ok=True)
        doctor = run_doctor(config, args, output)
        if not doctor.get("skipped"):
            print(terminal_text("🩺 Daily doctor finished; normal startup is continuing."))
        if not ffprobe and not args.dry_run:
            raise DownloadError("ffprobe is required to measure the downloaded previews. Install FFmpeg or use --ffprobe PATH.")
        status = run(args, output, ffprobe or args.ffprobe)
        if status == RESTART_EXIT_CODE:
            return restart_current_process(argv, output)
        if not args.dry_run and getattr(args, '_run_completed', False):
            _FINISHED_REVIEW_DESTINATIONS[output.resolve()] = (ffprobe or args.ffprobe,
                                                              shutil.which(args.ffmpeg) or args.ffmpeg)
        if not getattr(args, '_manual_caught_up', False) and not getattr(args, '_skip_requested', False):
            print_completion_console(
                output, status, getattr(args, "_completed_studio", ""),
                getattr(args, "_completed_category", ""),
                getattr(args, "_completed_processed", None),
                getattr(args, "_completed_errors", None),
                getattr(args, "_completed_total", None),
            )
        set_console_title(f"Clips4Sale Downloader v{VERSION} — finished")
        return status
    except (KeyboardInterrupt, EOFError):
        set_console_title(f"Clips4Sale Downloader v{VERSION} — cancelled")
        print("\nCancelled. Completed and partial files have been preserved.", file=sys.stderr)
        return 130
    except SystemExit as exc:
        if exc.code in (None, 0, 130):
            print("\nCancelled. Completed and partial files have been preserved.", file=sys.stderr)
            return 130
        raise
    except Exception as exc:
        if browser_closed_error(exc) and not os.environ.get(BROWSER_RECOVERY_ENV):
            os.environ[BROWSER_RECOVERY_ENV] = "1"
            print(terminal_text("🌐 Browser closed unexpectedly; reopening it and resuming the saved job..."),
                  file=sys.stderr, flush=True)
            return restart_current_process(argv, output)
        set_console_title(f"Clips4Sale Downloader v{VERSION} — error")
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
