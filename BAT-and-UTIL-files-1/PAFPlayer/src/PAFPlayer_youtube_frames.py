"""Follow a foreground YouTube browser window for the Waveshare artwork feed."""
from __future__ import annotations

import ctypes
import io
import os
import ntpath
import re
import threading
import time
from PAFPlayer_browser_timeline import BrowserTimeline


_BROWSERS = {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "vivaldi.exe", "opera.exe"}
_TITLE = re.compile(r"^(.+?)\s+[-–—]\s+YouTube(?:\s+[-–—]\s+.+)?$", re.I)


def youtube_title(title, executable):
    """Accept a video-style YouTube title only in a recognized browser."""
    if ntpath.basename(executable).casefold() not in _BROWSERS:
        return None
    match = _TITLE.fullmatch(title.strip())
    return match.group(1).strip() if match else None


def window_info(hwnd):
    """Return a recognized browser window's title and bounds on Windows."""
    if os.name != "nt":
        return None
    from ctypes import wintypes
    user = ctypes.WinDLL("user32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    user.GetForegroundWindow.restype = wintypes.HWND
    user.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                  ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    if not hwnd:
        return None
    size = min(4096, user.GetWindowTextLengthW(hwnd) + 1)
    title = ctypes.create_unicode_buffer(max(1, size))
    user.GetWindowTextW(hwnd, title, len(title))
    if not _TITLE.fullmatch(title.value.strip()):
        return None
    pid = wintypes.DWORD()
    user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    process = kernel.OpenProcess(0x1000, False, pid.value)
    if not process:
        return None
    try:
        path = ctypes.create_unicode_buffer(32768)
        length = wintypes.DWORD(len(path))
        if not kernel.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(length)):
            return None
        name = youtube_title(title.value, path.value)
    finally:
        kernel.CloseHandle(process)
    rect = wintypes.RECT()
    if not name or not user.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    bounds = (rect.left, rect.top, rect.right, rect.bottom)
    if bounds[2] <= bounds[0] or bounds[3] <= bounds[1]:
        return None
    return hwnd, name, bounds


def foreground_window():
    if os.name != "nt":
        return None
    from ctypes import wintypes
    user = ctypes.WinDLL("user32", use_last_error=True)
    user.GetForegroundWindow.restype = wintypes.HWND
    return window_info(user.GetForegroundWindow())


def open_youtube_windows():
    """Find previously observed browser windows even when they lose focus."""
    if os.name != "nt":
        return []
    from ctypes import wintypes
    user = ctypes.WinDLL("user32", use_last_error=True)
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    user.IsWindowVisible.argtypes = [wintypes.HWND]
    windows = []

    @callback_type
    def visit(hwnd, unused):
        if user.IsWindowVisible(hwnd):
            info = window_info(hwnd)
            if info:
                windows.append(info)
        return True

    user.EnumWindows(visit, 0)
    return windows


def usable_picture(picture):
    """Reject nearly black captures, including black fullscreen video surfaces."""
    from PIL import Image
    with Image.open(io.BytesIO(picture)) as image:
        width, height = image.size
        center = image.crop((width // 5, height // 5, width - width // 5, height - height // 5))
        histogram = center.convert("L").histogram()
    return sum(histogram[:17]) < sum(histogram) * 0.98


def waiting_picture(title):
    """Provide a readable frame while the browser surface cannot be captured."""
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new("RGB", (1024, 600), "#21132c")
    draw = ImageDraw.Draw(image)
    try:
        heading = ImageFont.truetype("segoeui.ttf", 44)
        body = ImageFont.truetype("segoeui.ttf", 26)
    except OSError:
        heading = body = ImageFont.load_default()
    draw.text((48, 180), "YouTube", font=heading, fill="#e77bff")
    draw.text((48, 250), "Waiting for a usable video image", font=body, fill="#e8d9ee")
    draw.text((48, 300), title[:55], font=body, fill="#c2a8ce")
    output = io.BytesIO()
    image.save(output, "JPEG", quality=85)
    return output.getvalue()


def capture_window(window):
    """Capture only the foreground window, and discard it if focus changed."""
    from PIL import ImageGrab
    if foreground_window() != window:
        return None
    image = ImageGrab.grab(bbox=window[2], all_screens=True)
    if foreground_window() != window:
        return None
    image.thumbnail((1024, 600))
    output = io.BytesIO()
    image.convert("RGB").save(output, "JPEG", quality=85)
    return output.getvalue()


def retained_window(previous, windows):
    """Keep only the same observed window and title while it is in the background."""
    if previous is None:
        return None
    return next((window for window in windows if window[:2] == previous), None)


class YouTubeFrameFeed:
    def __init__(self):
        self.lock = threading.Lock()
        self.worker = None
        self.last_request = 0.0
        self.frame = None
        self.picture = None
        self.generation = -10**9
        self.visit = -10**9

    def snapshot(self):
        with self.lock:
            self.last_request = time.monotonic()
            if self.worker is None:
                self.worker = threading.Thread(target=self._watch, name="paf-youtube-frames", daemon=True)
                self.worker.start()
            if self.frame and time.monotonic() - self.frame[0] < 8:
                return dict(self.frame[1], art_generation=self.generation)
            return None

    def artwork(self):
        with self.lock:
            if self.frame and time.monotonic() - self.frame[0] < 8:
                return self.picture
            return None

    def _watch(self):
        previous = None
        timeline_reader = BrowserTimeline()
        next_capture = 0.0
        missing = 0
        try:
            while True:
                with self.lock:
                    if time.monotonic() - self.last_request > 30:
                        return
                window, picture = None, None
                try:
                    foreground = foreground_window()
                    if foreground:
                        window = foreground
                        if window[:2] != previous:
                            next_capture = 0.0
                        if time.monotonic() >= next_capture:
                            next_capture = time.monotonic() + 5
                            candidate = capture_window(window)
                            if candidate and usable_picture(candidate):
                                picture = candidate
                    elif previous:
                        window = retained_window(previous, open_youtube_windows())
                except (ImportError, OSError, ValueError, RuntimeError):
                    pass
                if window and not picture and window[:2] != previous:
                    try:
                        picture = waiting_picture(window[1])
                    except (ImportError, OSError, ValueError):
                        pass
                progress = timeline_reader.read(window[1]) if window else None
                with self.lock:
                    if window:
                        missing = 0
                        identity = window[:2]
                        if identity != previous:
                            self.visit -= 1
                            self.picture = None
                        if picture:
                            self.generation -= 1
                            self.picture = picture
                        if self.picture:
                            self.frame = (time.monotonic(), {
                                "playing": True, "paused": False, "position_seconds": 0,
                                "duration_seconds": 0, "lyric_timeline": [], "track_visit": self.visit,
                                "metadata": {"Song": window[1], "Artist": "YouTube"},
                                "art_count": 1, "source": "youtube_frames",
                                **(progress or {"progress_available":False}),
                            })
                        else:
                            self.frame = None
                        previous = identity
                    elif previous and missing < 3:
                        missing += 1
                        if self.frame:
                            self.frame = (time.monotonic(), self.frame[1])
                    else:
                        self.frame, self.picture, previous = None, None, None
                        missing = 0
                time.sleep(1)
        finally:
            with self.lock:
                self.frame, self.picture, self.worker = None, None, None
