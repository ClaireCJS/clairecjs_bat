"""Follow a local VLC session for the Waveshare timed-text and artwork feeds."""
from __future__ import annotations

from base64 import b64encode
from bisect import bisect_right
from collections import defaultdict
from http.client import HTTPConnection, HTTPException
import json
import math
import os
from pathlib import Path
import re
import subprocess
import threading
import time
from urllib.parse import unquote, urlsplit


_CLOCK = re.compile(r"(\d+):(\d{2}):(\d{2})[,.](\d{3})")
_TEXT_CODECS = {"subrip", "ass", "ssa", "mov_text", "webvtt", "text", "sami", "microdvd"}
_VIDEO_SUFFIXES = {".mkv", ".mp4", ".m4v", ".avi", ".mov", ".webm", ".mpg", ".mpeg", ".ts", ".m2ts", ".wmv"}
_MAX_BYTES = 8 * 1024 * 1024
_FRAME_INTERVAL = 5.0


def subtitle_timeline(data):
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = data.decode("utf-16", errors="replace")
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252", errors="replace")
    events = defaultdict(list)
    for index, block in enumerate(re.split(r"\n[ \t]*\n", text.replace("\r\n", "\n").replace("\r", "\n"))):
        lines = block.splitlines()
        for line_index, line in enumerate(lines[:2]):
            if "-->" in line:
                bounds = [_CLOCK.search(piece) for piece in line.split("-->", 1)]
                break
        else:
            continue
        if not all(bounds):
            continue
        start, end = (int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000
                      for h, m, s, ms in (match.groups() for match in bounds))
        caption = re.sub(r"</?(?:i|b|u|font)(?:\s[^>]*)?>", "", "\n".join(lines[line_index+1:]), flags=re.I).strip()
        if caption and end > start:
            events[start].append((index, caption))
            events[end].append((index, None))
    timeline, active = [], {}
    for instant in sorted(events):
        for index, caption in events[instant]:
            if caption is None:
                active.pop(index, None)
            else:
                active[index] = caption
        caption = "\n".join(dict.fromkeys(active[index] for index in sorted(active)))
        if not timeline or timeline[-1][1] != caption:
            timeline.append((instant, caption))
    return timeline


def _local_video(uri):
    parts = urlsplit(uri)
    if parts.scheme != "file" or parts.netloc not in ("", "localhost"):
        return None
    name = unquote(parts.path)
    if os.name == "nt" and re.match(r"^/[A-Za-z]:/", name):
        name = name[1:]
    path = Path(name)
    return path if path.is_absolute() and path.suffix.lower() in _VIDEO_SUFFIXES and path.is_file() else None


def _playlist_uri(tree, expected):
    pending = [tree]
    while pending:
        item = pending.pop()
        if str(item.get("id")) == expected and isinstance(item.get("uri"), str):
            return item["uri"]
        pending.extend(item.get("children", ()))
    return ""


def _run(executable, arguments, *, timeout=12):
    return subprocess.run(
        [executable, *arguments], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        timeout=timeout, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
    ).stdout


def load_subtitles(video, tool_path):
    sidecar = video.with_suffix(".srt")
    timeline, duration = [], 0.0
    if sidecar.is_file():
        with sidecar.open("rb") as source:
            data = source.read(_MAX_BYTES + 1)
        if len(data) <= _MAX_BYTES:
            timeline = subtitle_timeline(data)
    probe = tool_path("ffprobe")
    if not probe:
        return timeline, duration
    try:
        report = json.loads(_run(probe, ["-v", "error", "-protocol_whitelist", "file",
                                         "-show_format", "-show_streams", "-of", "json", str(video)]))
        duration = float(report.get("format", {}).get("duration", 0))
    except (OSError, ValueError, subprocess.SubprocessError):
        return timeline, duration
    if timeline:
        return timeline, duration
    streams = [stream for stream in report.get("streams", ())
               if stream.get("codec_type") == "subtitle" and stream.get("codec_name") in _TEXT_CODECS]
    converter = tool_path("ffmpeg")
    if not streams or not converter:
        return [], duration
    selected = next((stream for stream in streams if stream.get("disposition", {}).get("default")), streams[0])
    data = _run(converter, ["-nostdin", "-v", "error", "-protocol_whitelist", "file", "-i", str(video),
                            "-map", f"0:{selected['index']}", "-f", "srt", "pipe:1"])
    return (subtitle_timeline(data) if len(data) <= _MAX_BYTES else []), duration


def clock_position(status, duration):
    whole = float(status.get("time", 0))
    fraction = float(status.get("position", 0))
    length = float(status.get("length", 0))
    # VLC 3 truncates both time and length to seconds. Use precise file duration
    # when it agrees with VLC, and keep the estimate inside VLC's reported second.
    if length > 0 and length <= duration < length + 1 and 0 <= fraction <= 1:
        return max(whole, min(whole + 0.999, fraction * duration))
    return max(0.0, whole)


def video_frame(video, position, tool_path):
    converter = tool_path("ffmpeg")
    if not converter:
        return None
    sample = subprocess.run(
        [converter, "-nostdin", "-v", "info", "-ss", f"{position:.3f}",
         "-protocol_whitelist", "file", "-i", str(video), "-map", "0:V:0",
         "-frames:v", "1", "-vf", "scale=1024:600:force_original_aspect_ratio=decrease,"
         "scale=trunc(iw/2)*2:trunc(ih/2)*2,blackframe=amount=98:threshold=30",
         "-c:v", "mjpeg", "-pix_fmt", "yuvj420p", "-q:v", "5", "-f", "image2pipe", "pipe:1"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=4, check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    # The filter logs a match only when at least 98% of this frame is black.
    if re.search(rb"\bframe:\s*0\s+pblack:", sample.stderr):
        return None
    data = sample.stdout
    return data if 4 <= len(data) <= 1024 * 1024 and data.startswith(b"\xff\xd8") else None


class VLCSubtitleFeed:
    def __init__(self, password, tool_path, port=8080):
        self.auth = "Basic " + b64encode((":" + password).encode()).decode()
        self.port = port
        self.tool_path = tool_path
        self.lock = threading.Lock()
        self.worker = None
        self.last_request = 0.0
        self.frame = None
        self.visit = -1
        self.picture = None
        self.picture_generation = -1
        self.capture_worker = None
        self.capture_epoch = 0

    def _get(self, endpoint):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=0.45)
        try:
            connection.request("GET", "/requests/" + endpoint, headers={"Authorization": self.auth})
            response = connection.getresponse()
            if response.status != 200:
                return {}
            raw = response.read(_MAX_BYTES + 1)
            return json.loads(raw) if len(raw) <= _MAX_BYTES else {}
        finally:
            connection.close()

    def snapshot(self):
        with self.lock:
            self.last_request = time.monotonic()
            if self.worker is None:
                self.worker = threading.Thread(target=self._watch, name="paf-vlc-subtitles", daemon=True)
                self.worker.start()
            frame, picture = self._recent()
            if picture:
                return dict(frame, art_count=1, art_generation=self.picture_generation)
            return frame if frame and frame["lyric_timeline"] else None

    def artwork(self):
        """Return None for music, empty bytes while waiting for a VLC frame."""
        with self.lock:
            frame, picture = self._recent()
            if picture:
                return picture
            return b"" if frame and frame["lyric_timeline"] else None

    def _recent(self):
        if self.frame and time.time() - self.frame["lyric_clock_epoch"] < 1.0:
            return self.frame, self.picture
        return None, None

    def _capture(self, video, position, epoch):
        picture = None
        try:
            picture = video_frame(video, position, self.tool_path)
        except (ImportError, OSError, ValueError, subprocess.SubprocessError):
            pass
        finally:
            with self.lock:
                if picture and self.frame and epoch == self.capture_epoch:
                    self.picture = picture
                    self.picture_generation -= 1
                self.capture_worker = None

    def _clear_picture(self):
        self.capture_epoch += 1
        self.picture = None

    def _watch(self):
        previous_id, video, timeline, times, duration = None, None, [], [], 0.0
        last_clock, next_capture = None, 0.0
        try:
            while True:
                with self.lock:
                    if time.monotonic() - self.last_request > 5:
                        return
                frame, wait = None, 0.25
                try:
                    part = self._get("status.json")
                    sampled = time.time()
                    state = part.get("state")
                    item = str(part.get("currentplid", -1))
                    if state not in ("playing", "paused") or item == "-1":
                        previous_id = None
                        wait = 0.6
                    elif item != previous_id:
                        with self.lock:
                            self.frame = None
                            self._clear_picture()
                        last_clock, next_capture = None, 0.0
                        video = _local_video(_playlist_uri(self._get("playlist.json"), item))
                        previous_id = item
                        timeline, times, duration = [], [], 0.0
                        timeline, duration = load_subtitles(video, self.tool_path) if video else ([], 0.0)
                        times = [instant for instant, _ in timeline]
                        self.visit -= 1
                        # Subtitle discovery may take time. Fetch a fresh clock next pass.
                        continue
                    elif video:
                        rate = float(part.get("rate", 1))
                        delay = float(part.get("subtitledelay", 0))
                        position = clock_position(part, duration)
                        if all(map(math.isfinite, (rate, delay, position))) and rate > 0:
                            cue = bisect_right(times, position - delay)
                            # Include the active cue and enough future cues for local scheduling.
                            start = max(0, cue - 1)
                            window = [(max(0, instant + delay), caption)
                                      for instant, caption in timeline[start:cue+24]]
                            frame = {
                                "playing": state == "playing", "paused": state == "paused",
                                "speed": rate, "lyric_position_seconds": position, "lyric_clock_epoch": sampled,
                                "position_seconds": position,
                                "duration_seconds": duration if math.isfinite(duration) and duration > 0 else part.get("length", 0),
                                "lyric_timeline": window, "karaoke_offset_seconds": 0,
                                "track_visit": self.visit, "metadata": {"Song": video.stem, "Artist": "VLC"},
                                "art_count": 0, "waveshare_reverse_emoji": False,
                                "source": "vlc_subtitles",
                            }
                except (OSError, ValueError, TypeError, KeyError, HTTPException, subprocess.SubprocessError):
                    wait = 0.6
                with self.lock:
                    self.frame = frame
                    if frame is None:
                        if last_clock is not None:
                            self._clear_picture()
                        last_clock, next_capture = None, 0.0
                    else:
                        now = time.monotonic()
                        moving = frame["playing"]
                        if last_clock is not None:
                            previous_time, previous_position, previous_speed = last_clock
                            expected = previous_position + (now - previous_time) * previous_speed
                            tolerance = 0.05 if not moving and previous_speed == 0 else 1.25
                            if abs(position - expected) > tolerance:
                                self.capture_epoch += 1
                                next_capture = 0.0
                        last_clock = (now, position, rate if moving else 0.0)
                        if not self.capture_worker and now >= next_capture and (moving or next_capture == 0.0):
                            next_capture = now + (_FRAME_INTERVAL if self.picture else 1.0)
                            self.capture_worker = threading.Thread(target=self._capture, name="paf-vlc-frame",
                                args=(video, position, self.capture_epoch), daemon=True)
                            self.capture_worker.start()
                time.sleep(wait)
        finally:
            with self.lock:
                self.frame = None
                self._clear_picture()
                self.worker = None
