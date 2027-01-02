"""Download media visible in a member's FetLife galleries.

This mode uses a dedicated persistent browser profile and ordinary, paced page
visits. It does not use hidden APIs or work around access restrictions.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections import Counter
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, urlopen


ACCOUNT = re.compile(r"^/users/(\d+)(?:/(pictures|videos)(?:/\d+)?)?/?$", re.I)
VANITY = re.compile(r"^/([A-Za-z0-9_-]+)(?:/(pictures|videos)(?:/(\d+))?)?/?$", re.I)
ITEM = re.compile(r"^/users/(\d+)/(pictures|videos)/(\d+)/?$", re.I)
EXTENSIONS = {
    "image/jpeg": ".jpg", "image/png": ".png", "image/gif": ".gif",
    "image/webp": ".webp", "image/avif": ".avif",
    "video/mp4": ".mp4", "video/webm": ".webm",
    "video/quicktime": ".mov", "video/ogg": ".ogv",
}
STREAM_EXTENSIONS = {".m3u8", ".mpd"}
STREAM_MIMES = {"application/vnd.apple.mpegurl", "application/x-mpegurl",
                "application/dash+xml"}
FORBIDDEN_CATEGORIES = {
    "sounding", "farting", "belching", "scat", "feces", "faeces", "poo",
    "poop", "urine", "urination", "pee", "piss", "vomit", "vomiting",
}
KNOWN_PLACEHOLDER_HASHES = {
    # FetLife's generic heart logo was incorrectly saved for 459 picture IDs.
    "f2862b575c0ed4b3003fe507d6df76f6d46be29a0c7677bfffe5c5586431242c",
}


class JobStopped(BaseException):
    """A console pause-menu action stopped this job at a safe boundary."""


def controlled_pump(page, controls, panel, milliseconds):
    page.wait_for_timeout(milliseconds)
    if controls and not controls.checkpoint(panel, 'FetLife wait'):
        raise JobStopped()


def say(message: str):
    """Keep older Windows code pages from rejecting decorative symbols."""
    encoding = sys.stdout.encoding or "utf-8"
    print(message.encode(encoding, errors="replace").decode(encoding))


def forbidden_tag(tags):
    for tag in tags or ():
        normalized = re.sub(r"\s+", " ", str(tag or "")).strip().casefold()
        for term in FORBIDDEN_CATEGORIES:
            if term in normalized:
                return term
    return None


def account_url_parts(url: str):
    parsed = urlsplit(url)
    match = ACCOUNT.fullmatch(parsed.path)
    if parsed.scheme != "https" or parsed.hostname not in {"fetlife.com", "www.fetlife.com"}:
        raise ValueError("Use an HTTPS FetLife member profile, pictures, or videos URL.")
    if match:
        return match.group(1), match.group(2)
    vanity = VANITY.fullmatch(parsed.path)
    if vanity and vanity.group(1).casefold() not in {"users", "login", "signin", "help", "videos", "pictures"}:
        return None, vanity.group(2)
    raise ValueError("Use an HTTPS FetLife member profile, pictures, or videos URL.")


def item_key(url: str, owners):
    """Identify an item belonging to a numeric or vanity account route."""
    parsed = urlsplit(urljoin("https://fetlife.com", url))
    if parsed.scheme != "https" or parsed.hostname not in {"fetlife.com", "www.fetlife.com"}:
        return None
    accepted = {str(owner).casefold() for owner in (owners if isinstance(owners, (set, tuple, list)) else (owners,))}
    match = ITEM.fullmatch(parsed.path)
    if match and match.group(1).casefold() in accepted:
        return match.group(2), match.group(3)
    vanity = VANITY.fullmatch(parsed.path)
    if vanity and vanity.group(1).casefold() in accepted and vanity.group(2) and vanity.group(3):
        return vanity.group(2), vanity.group(3)
    return None


def numeric_owner_from_gallery(page, kind: str):
    """Optionally recognize one numeric owner in a gallery's own item links."""
    hrefs = page.evaluate("""() => Array.from(document.querySelectorAll('a[href]'), a => a.href)""")
    ids = {match.group(1) for href in hrefs
           if (match := ITEM.fullmatch(urlsplit(href).path)) and match.group(2) == kind}
    if len(ids) == 1:
        return ids.pop()
    path = urlsplit(page.url).path
    gallery = ACCOUNT.fullmatch(path)
    if gallery and gallery.group(2) == kind:
        return gallery.group(1)
    return None


def requested_collections(url: str, owner: str, requested_kind: str | None):
    """Return gallery work, or a single item when its own URL was supplied."""
    single = item_key(url, owner)
    if single:
        return [(single[0], {url})]
    if requested_kind in {"pictures", "videos"}:
        return [(requested_kind, None)]
    return [("pictures", None), ("videos", None)]


def username_from_page(page, user_id: str, safe_filename):
    raw = page.evaluate("""() => {
        const h = document.querySelector('h1');
        const meta = document.querySelector('meta[property="og:title"]');
        return (h?.innerText || meta?.content || '').trim();
    }""")
    raw = re.sub(r"\s*[|–—-]\s*FetLife.*$", "", raw or "", flags=re.I).strip()
    raw = raw.lstrip("@").strip()
    return safe_filename(raw or f"user-{user_id}")[:80]


def profile_gallery_urls(page, owner: str, profile_url: str):
    """Prefer gallery links on the profile, falling back to its URL path."""
    anchors = page.evaluate("""() => Array.from(document.querySelectorAll('a[href]'),
        a => ({href: a.href, text: (a.textContent || '').trim()}))""")
    galleries = {}
    numeric = {}
    for anchor in anchors:
        href = anchor.get("href", "")
        parsed = urlsplit(href)
        if parsed.scheme != "https" or parsed.hostname not in {"fetlife.com", "www.fetlife.com"}:
            continue
        match = ACCOUNT.fullmatch(parsed.path)
        if match and match.group(2) and not ITEM.fullmatch(parsed.path):
            if match.group(1) == owner:
                galleries[match.group(2)] = href
            elif not owner.isdigit() and match.group(2).casefold() in anchor.get("text", "").casefold():
                numeric.setdefault(match.group(1), {})[match.group(2)] = href
            continue
        vanity = VANITY.fullmatch(parsed.path)
        if vanity and vanity.group(1).casefold() == owner.casefold() and vanity.group(2) and not vanity.group(3):
            galleries[vanity.group(2)] = href
    if len(numeric) == 1:
        for kind, href in next(iter(numeric.values())).items():
            galleries.setdefault(kind, href)
    return {kind: galleries.get(kind, profile_url.rstrip("/") + f"/{kind}")
            for kind in ("pictures", "videos")}


def account_library_root():
    for name in ('PRN', 'PRN1'):
        value = os.environ.get(name, '').strip().strip('"')
        if value:
            return Path(os.path.expandvars(value)).expanduser() / 'accounts'
    return Path(r'M:\p\accounts')


def destination_for(user: str, requested: Path | None, input_fn=input):
    """Offer only existing account roots as defaults, then require a choice."""
    roots = []
    env = (os.environ.get("PRN", "") or os.environ.get("PRN1", "")).strip()
    if env:
        p = Path(os.path.expandvars(env)).expanduser() / "accounts"
        if p.is_dir():
            roots.append(p)
    fallback = Path(r"M:\p\accounts")
    if fallback.is_dir() and fallback not in roots:
        roots.append(fallback)
    choices = []
    for root in roots:
        choices.append((f"📦 account library: {root}", root / f"{user}@fetlife"))
    choices.append(("📍 current folder", Path.cwd() / f"{user}@fetlife"))
    if requested is not None:
        path = requested.expanduser().resolve()
        if all(path != value.resolve() for _, value in choices):
            choices.append(("📂 requested folder", path))
    say("\n📁 Choose where FetLife media will be saved:")
    for index, (label, path) in enumerate(choices, 1):
        say(f"  {index}. {label} → {path}")
    custom = len(choices) + 1
    say(f"  {custom}. ✏️  Enter another location")
    say("  0. ❌ Cancel")
    while True:
        answer = input_fn("Destination number (Enter=1): ").strip()
        if not answer and roots:
            answer = "1"
        if answer == "0":
            raise KeyboardInterrupt
        if answer == str(custom):
            entered = input_fn("Full folder path: ").strip().strip('"')
            if not entered:
                continue
            target = Path(os.path.expandvars(entered)).expanduser().resolve()
            if input_fn(f"Use {target}? Type YES: ").strip().casefold() != "yes":
                continue
        elif answer.isdigit() and 1 <= int(answer) <= len(choices):
            target = choices[int(answer) - 1][1].resolve()
        else:
            print("Choose a listed number or the custom option.")
            continue
        if target.exists() and not target.is_dir():
            print(f"That path is a file: {target}")
            continue
        target.mkdir(parents=True, exist_ok=True)
        say(f"✅ Saving to {target}\n")
        return target


def gallery_links(page, owners, kind: str):
    hrefs = page.evaluate("""() => Array.from(document.querySelectorAll('a[href]'), a => a.href)""")
    return {urljoin("https://fetlife.com", href).split("#", 1)[0]
            for href in hrefs if item_key(href, owners) and item_key(href, owners)[0] == kind}


def discover(page, url: str, owner: str, kind: str, panel, max_scrolls=2000, controls=None):
    panel.log(f"🔎 Opening {kind} gallery: {url}")
    page.goto(url, wait_until="domcontentloaded", timeout=45000)
    if "login" in urlsplit(page.url).path.casefold():
        raise RuntimeError("Login is required in the FetLife browser window.")
    found = set()
    owners = {owner}
    stable = 0
    for scroll in range(max_scrolls):
        if controls and not controls.checkpoint(panel, 'gallery scroll'):
            raise JobStopped()
        old_count = len(found)
        numeric = numeric_owner_from_gallery(page, kind)
        if numeric:
            owners.add(numeric)
        found.update(gallery_links(page, owners, kind))
        bottom = page.evaluate("() => (window.scrollY + window.innerHeight) >= (document.scrollingElement?.scrollHeight || 0) - 10")
        panel.transfer_progress(len(found), 0, f"🔎 {kind}: {len(found)} discovered; scroll {scroll + 1}")
        stable = stable + 1 if bottom and len(found) == old_count else 0
        if stable >= 5:
            break
        page.evaluate("() => window.scrollBy(0, Math.max(500, window.innerHeight * 0.8))")
        panel.wait(random.uniform(2.0, 3.2),
                   pump=lambda milliseconds: controlled_pump(page, controls, panel, milliseconds),
                   label=f"{kind} gallery scroll", title="FetLife Downloader")
    else:
        raise RuntimeError(f"{kind} gallery did not settle after {max_scrolls} scrolls; no partial gallery will be called complete.")
    panel.transfer_progress(len(found), len(found), f"🔎 {kind} discovery complete")
    panel.log(f"✅ Found {len(found)} {kind} items.")
    return found, owners


def next_link(page, owners, kind: str):
    hrefs = page.evaluate("""() => Array.from(document.querySelectorAll('a[rel="next"], a[aria-label*="next" i], a[title*="next" i]'), a => a.href)""")
    for href in hrefs:
        key = item_key(href, owners)
        if key and key[0] == kind:
            return urljoin("https://fetlife.com", href)
    return None


def media_details(page, kind: str):
    return page.evaluate("""kind => {
        const meta = name => document.querySelector(`meta[property="${name}"]`)?.content || '';
        const media = kind === 'pictures'
            ? Array.from(document.querySelectorAll('main img[src], article img[src], figure img[src], img[src], img[srcset], picture source[srcset]'))
            : Array.from(document.querySelectorAll('video[src], video source[src]'));
        const candidates = media.map(e => ({
            url: e.currentSrc || e.src || (e.srcset || '').split(',').pop().trim().split(/\\s+/)[0],
            area: (e.naturalWidth || e.videoWidth || e.width || 0) * (e.naturalHeight || e.videoHeight || e.height || 0),
            primary: !!e.closest('main, article, figure')
        })).filter(e => /^https:\\/\\//.test(e.url) && !e.url.startsWith('blob:'));
        const preferred = kind === 'pictures' ? '' : meta('og:video');
        if (preferred && /^https:\\/\\//.test(preferred)) candidates.push({url: preferred, area: 1e9});
        candidates.sort((a,b) => (Number(b.primary) - Number(a.primary)) || b.area - a.area);
        return {
            urls: [...new Set(candidates.map(e => e.url))],
            title: meta('og:title') || document.querySelector('h1')?.innerText || '',
            tags: [...new Set([
                ...Array.from(document.querySelectorAll('meta[property="article:tag"], meta[name="keywords"]')).flatMap(e => (e.content || '').split(',')),
                ...Array.from(document.querySelectorAll('[rel="tag"], a[href*="/tags/"]')).map(e => e.textContent || '')
            ].map(s => s.trim()).filter(Boolean))],
            posted: document.querySelector('time[datetime]')?.dateTime ||
                document.querySelector('meta[property="article:published_time"]')?.content || ''
        };
    }""", kind)


def video_source(url: str, content_type: str = ""):
    """Recognize complete video files or manifests, never individual segments."""
    ext = Path(urlsplit(url).path).suffix.casefold()
    mime = content_type.partition(";")[0].strip().casefold()
    return (ext in {".mp4", ".webm", ".mov", ".ogv", *STREAM_EXTENSIONS}
            or mime in {"video/mp4", "video/webm", "video/quicktime", "video/ogg", *STREAM_MIMES})


def stream_source(url: str, content_type: str = ""):
    return (Path(urlsplit(url).path).suffix.casefold() in STREAM_EXTENSIONS
            or content_type.partition(";")[0].strip().casefold() in STREAM_MIMES)


def nested_video_urls(value, depth=0):
    """Find media URLs in already-loaded page/player JSON without new requests."""
    if depth > 12:
        return []
    if isinstance(value, str):
        return [value] if value.startswith("https://") and video_source(value) else []
    if isinstance(value, dict):
        return [url for child in value.values() for url in nested_video_urls(child, depth + 1)]
    if isinstance(value, list):
        return [url for child in value for url in nested_video_urls(child, depth + 1)]
    return []


def video_sources_from_page(page, observed: list, panel):
    """Combine DOM, resource timing, and the player's actual media requests."""
    details = media_details(page, "videos")
    candidates = [(url, "") for url in details["urls"] if video_source(url)]
    candidates.extend(observed)
    if not candidates:
        try:
            hydration = page.evaluate("() => window.__remixContext || {}")
            candidates.extend((url, "") for url in nested_video_urls(hydration))
        except Exception:
            pass
    if not observed:
        panel.draw_status("🎞️ Waiting for the video player to expose its stream...")
        try:
            # A player button may start playback immediately. Mute existing and
            # newly inserted video elements before touching the player controls.
            page.evaluate("""() => {
                const mute = v => { v.muted = true; v.defaultMuted = true; v.volume = 0; };
                document.querySelectorAll('video').forEach(mute);
                if (!window.__fetlifeDownloaderMuteObserver) {
                    window.__fetlifeDownloaderMuteObserver = new MutationObserver(() =>
                        document.querySelectorAll('video').forEach(mute));
                    window.__fetlifeDownloaderMuteObserver.observe(document.documentElement,
                        {childList: true, subtree: true});
                }
            }""")
            video = page.locator("video").first
            if video.count():
                video.evaluate("v => { v.muted = true; v.volume = 0; const result = v.play(); if (result?.catch) result.catch(() => {}); }")
            else:
                button = page.locator('button[aria-label*="play" i], [role="button"][aria-label*="play" i]').first
                if button.count():
                    button.click(timeout=2000)
            page.wait_for_timeout(1800)
            page.evaluate("() => { for (const v of document.querySelectorAll('video')) { v.muted = true; v.volume = 0; v.pause(); } }")
        except Exception:
            pass
        details = media_details(page, "videos")
        candidates.extend((url, "") for url in details["urls"] if video_source(url))
        candidates.extend(observed)
    resources = page.evaluate("""() => performance.getEntriesByType('resource').map(e => e.name)""")
    candidates.extend((url, "") for url in resources if video_source(url))
    unique = {}
    for url, mime in candidates:
        if urlsplit(url).scheme == "https":
            unique[url] = mime or unique.get(url, "")
    return details, [(url, mime) for url, mime in unique.items()]


def verify_video_file(path: Path, ffprobe: str):
    executable = shutil.which(ffprobe)
    if not executable:
        raise RuntimeError("ffprobe is required to verify a saved FetLife video.")
    result = subprocess.run([executable, "-v", "error", "-show_entries", "stream=codec_type",
                             "-of", "json", str(path)], capture_output=True, text=True,
                            timeout=60, check=False)
    if result.returncode:
        raise RuntimeError(f"ffprobe could not verify {path.name}: {result.stderr.strip()[:200]}")
    try:
        streams = json.loads(result.stdout).get("streams", [])
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"ffprobe returned invalid data for {path.name}") from exc
    if not any(stream.get("codec_type") == "video" for stream in streams):
        raise RuntimeError(f"No video stream found in {path.name}")


def video_duration(path: Path, ffprobe: str):
    executable = shutil.which(ffprobe)
    if not executable:
        return None
    result = subprocess.run([executable, "-v", "error", "-show_entries", "format=duration",
                             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                            capture_output=True, text=True, timeout=60, check=False)
    try:
        duration = float(result.stdout.strip())
        return duration if result.returncode == 0 and duration > 0 else None
    except ValueError:
        return None


def watch_video(page, path: Path, panel, ffprobe: str, *, long_watch: bool = False, controls=None):
    """Seek and play a random share of the saved video's duration, always muted."""
    duration = video_duration(path, ffprobe)
    if not duration:
        panel.log("⚠️ Cannot measure video duration; skipping the watch timer.")
        return
    try:
        video = page.locator("video").first
        if not video.count():
            panel.log("⚠️ No playable video element was exposed; skipping the watch timer.")
            return
        share = random.uniform(0.04, 0.11)
        if random.random() < 0.12:
            share = random.uniform(0.02, 0.04) if random.random() < 0.5 else random.uniform(0.11, 0.16)
        if long_watch:
            requested = random.uniform(180, 900) if random.randrange(8) == 0 else random.uniform(120, 240)
            remaining = min(duration, requested)
            share = remaining / duration
        else:
            remaining = duration * share
        watch_total = remaining
        watched = 0.0
        panel.log(f"🔇 Watching muted video for {remaining:.1f}s ({share:.1%} of {duration:.1f}s).")
        while remaining > 0:
            segment = min(remaining, random.uniform(3.0, 10.0))
            position = random.uniform(0, max(0, duration - segment))
            video.evaluate("(v, position) => { v.muted = true; v.defaultMuted = true; v.volume = 0; v.currentTime = position; const playing = v.play(); if (playing?.catch) playing.catch(() => {}); }", position)
            try:
                panel.wait(segment,
                           pump=lambda milliseconds: controlled_pump(page, controls, panel, milliseconds),
                           label=f"🔇 muted watch {watched + segment:.1f}/{watch_total:.1f}s • seek {position:.1f}s",
                           title="FetLife Downloader")
            finally:
                video.evaluate("v => { v.muted = true; v.volume = 0; v.pause(); }")
            watched += segment
            remaining -= segment
    except Exception as exc:
        panel.log(f"⚠️ Browser player could not complete the muted watch: {exc}")


def download_stream(context, url, kind, user, item_id, details, folder, panel,
                    safe_filename, collision_path, ffmpeg, ffprobe):
    executable = shutil.which(ffmpeg)
    if not executable:
        raise RuntimeError("ffmpeg is required for HLS/DASH video streams.")
    target = collision_path(folder / filename(user, kind, details.get("posted"), item_id,
                                              details.get("title"), ".mp4", safe_filename))
    part = collision_path(target.with_name(target.name + ".part"))
    cookies = context.cookies([url])
    cookie = "; ".join(f"{c['name']}={c['value']}" for c in cookies)
    headers = "Referer: https://fetlife.com/\r\nUser-Agent: Mozilla/5.0\r\n"
    if cookie:
        headers += f"Cookie: {cookie}\r\n"
    command = [executable, "-hide_banner", "-loglevel", "error", "-nostdin", "-headers", headers,
               "-i", url, "-c", "copy", "-f", "mp4", str(part)]
    tail = []
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                               text=True, encoding="utf-8", errors="replace")

    def collect_errors():
        for line in process.stderr:
            tail.append(line.strip())
            if len(tail) > 12:
                tail.pop(0)

    reader = threading.Thread(target=collect_errors, daemon=True)
    reader.start()
    started = time.monotonic()
    try:
        while process.poll() is None:
            elapsed = int(time.monotonic() - started)
            size = part.stat().st_size if part.exists() else 0
            panel.draw_status(f"📥 Streaming video {item_id}: {size / 1048576:.1f} MB • {elapsed}s elapsed")
            time.sleep(1)
        reader.join(timeout=2)
        if process.returncode:
            raise RuntimeError(f"ffmpeg could not save the stream: {' '.join(tail[-3:])[:300]}")
        verify_video_file(part, ffprobe)
        part.replace(target)
        return target, hash_file(target)
    except BaseException:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        raise


def timestamp(raw: str):
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).strftime("%Y%m%d%H%M")
    except (ValueError, AttributeError):
        return datetime.now().strftime("%Y%m%d%H%M")


def filename(user, kind, posted, item_id, title, extension, safe_filename):
    title = re.sub(r"\s*[|–—-]\s*FetLife.*$", "", title or "", flags=re.I)
    title = re.sub(r'^' + re.escape(user) + r'(?=$|[_\s:|–—-])[_\s:|–—-]*', '', title, flags=re.I)
    # FetLife uses underscores as visual separators in titles such as
    # "Pineapple_June_ Picture"; make those separators readable in filenames.
    title = re.sub(r"_+(?=\s|$)", " - ", title)
    title = title.strip(' _-') or 'Picture'
    title = safe_filename(title)[:90]
    role = "video_" if kind == "videos" else ""
    return f"{user}@fetlife_{role}{timestamp(posted)}_{item_id}_{title}{extension}"


def read_history(path: Path):
    records = {}
    if path.exists():
        with path.open("r", encoding="utf-8") as stream:
            for line in stream:
                try:
                    record = json.loads(line)
                    records[record["key"]] = record
                except (json.JSONDecodeError, KeyError):
                    continue  # a power loss may leave a partial final line
    return records


def verified(path: Path, digest: str):
    if not path.is_file() or path.stat().st_size == 0:
        return False
    check = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            check.update(chunk)
    return check.hexdigest() == digest


def hash_file(path: Path):
    check = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            check.update(chunk)
    return check.hexdigest()


def record_history(path: Path, record: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def repair_filename(name: str) -> str:
    """Remove a repeated account prefix from the title of a FetLife filename."""
    match = re.match(r'^(?P<user>[^\\/]+?)@fetlife_(?P<role>video_)?(?P<date>\d{12})_(?P<id>\d+)_(?P<title>.+)(?P<ext>\.[^.]+)$', name, re.I)
    if not match:
        return name
    user, title = match.group('user', 'title')
    prefix = re.match(r'^' + re.escape(user) + r'(?=$|[_\s:|–—-])[_\s:|–—-]*', title, re.I)
    if not prefix:
        return name
    title = title[prefix.end():].strip(' _-') or 'Picture'
    return f"{user}@fetlife_{match.group('role') or ''}{match.group('date')}_{match.group('id')}_{title}{match.group('ext')}"


def daily_filename_doctor(parent, panel, controls):
    """Fix recognized names once per day, preserving collisions and history."""
    ledger = parent.DownloadDatabase(parent.PRIVATE_DATABASE_PATH)
    today = datetime.now().date().isoformat()
    try:
        root = account_library_root()
        if not root.is_dir():
            return
        panel.log('🩺 Daily FetLife filename doctor: P pauses; while paused N skips the doctor.')
        history_path = parent.HISTORY_ROOT / 'fetlife-downloads.jsonl'
        ledger.connection.execute('CREATE TABLE IF NOT EXISTS filename_rename_journal '
                                  '(source TEXT PRIMARY KEY, target TEXT NOT NULL, records TEXT NOT NULL, '
                                  'status TEXT NOT NULL, sha256 TEXT NOT NULL)')
        for source_text, target_text, raw_records, expected_hash in ledger.connection.execute(
                "SELECT source, target, records, sha256 FROM filename_rename_journal WHERE status='pending'").fetchall():
            source, target = Path(source_text), Path(target_text)
            if source.exists() and not target.exists():
                if hash_file(source) != expected_hash:
                    panel.log(f'⚠️ Rename recovery needs review: source changed: {source.name}')
                    continue
                source.rename(target)
            elif source.exists() or not target.exists():
                panel.log(f'⚠️ Rename recovery needs review: {source.name}; both or neither path exists.')
                continue
            if hash_file(target) != expected_hash:
                panel.log(f'⚠️ Rename recovery needs review: target differs: {target.name}')
                continue
            for record in json.loads(raw_records):
                record_history(history_path, record)
            ledger.connection.execute("UPDATE filename_rename_journal SET status='complete' WHERE source=?", (source_text,))
            panel.log(f'🛟 Recovered interrupted rename: {target.name}')
        if ledger.metadata('fetlife-filename-doctor-date') == today:
            return
        records = read_history(history_path)
        by_name = {}
        for record in records.values():
            by_name.setdefault(record.get('file', ''), []).append(record)
        preview = []
        for directory, subdirs, files in os.walk(root, followlinks=False):
            subdirs[:] = [part for part in subdirs if not (Path(directory) / part).is_symlink()]
            if not controls.checkpoint(panel, 'filename doctor preview'):
                if controls.skip_requested.is_set():
                    controls.skip_requested.clear()
                    controls.stop_requested.clear()
                    panel.log('⏭️ Filename doctor skipped; it will be offered again next run.')
                    return
                raise JobStopped()
            panel.draw_status(f'🩺 Previewing filenames: {len(preview)} changes found • {directory}')
            for name in files:
                fixed = repair_filename(name)
                if fixed != name and (Path(directory) / name).is_file():
                    preview.append((name, fixed))
        panel.log(f'🩺 Filename doctor preview: {len(preview)} possible changes.')
        for before, after in preview[:5]:
            panel.log(f'   {before} → {after}')
        if preview and sys.stdin.isatty():
            while True:
                with controls.suspend_input(), panel._lock:
                    answer = input('Filename doctor: [Y]es / [R]eview all / [S]kip today / [N]ot now: ').strip().casefold()
                if answer != 'r':
                    break
                for before, after in preview:
                    panel.log(f'   {before} → {after}')
            if answer == 's':
                ledger.set_metadata(**{'fetlife-filename-doctor-date': today})
                panel.log('⏭️ Filename doctor skipped today.')
                return
            if answer not in {'', 'y', 'yes'}:
                panel.log('⏭️ Filename doctor postponed.')
                return
        changed = scanned = 0
        for directory, subdirs, files in os.walk(root, followlinks=False):
            subdirs[:] = [part for part in subdirs if not (Path(directory) / part).is_symlink()]
            for name in files:
                if not controls.checkpoint(panel, 'filename doctor'):
                    if controls.skip_requested.is_set():
                        controls.skip_requested.clear()
                        controls.stop_requested.clear()
                        panel.log('⏭️ Filename doctor skipped; it will be offered again next run.')
                        return
                    raise JobStopped()
                scanned += 1
                if scanned % 100 == 1:
                    panel.draw_status(f'🩺 Filename doctor: {scanned} files checked; {changed} renamed')
                corrected = repair_filename(name)
                if corrected == name:
                    continue
                source = Path(directory) / name
                if source.is_symlink() or not source.is_file():
                    continue
                target = parent.collision_path(source.with_name(corrected))
                expected_hash = hash_file(source)
                updates = [dict(record, file=target.name) for record in by_name.get(name, [])
                           if str(record.get('key', '')).casefold().startswith(name.split('@', 1)[0].casefold() + ':')
                           and record.get('sha256') == expected_hash]
                ledger.connection.execute('INSERT OR REPLACE INTO filename_rename_journal '
                                          '(source,target,records,status,sha256) VALUES (?,?,?,?,?)',
                                          (str(source), str(target), json.dumps(updates, ensure_ascii=False), 'pending', expected_hash))
                source.rename(target)
                for record in updates:
                    record_history(history_path, record)
                ledger.connection.execute("UPDATE filename_rename_journal SET status='complete' WHERE source=?", (str(source),))
                changed += 1
                panel.log(f'🩺 Renamed: {name} → {target.name}')
        ledger.set_metadata(**{'fetlife-filename-doctor-date': today})
        panel.log(f'✅ Filename doctor: {scanned} files checked, {changed} renamed.')
    finally:
        ledger.close()


def review_misplaced_downloads(sources, history_path, input_fn=input, progress=None):
    """Offer to move misplaced files; verify each new copy before recycling its original."""
    root = account_library_root().expanduser().resolve()
    candidates = []
    seen = set()
    sources = list(sources)
    scanned = 0
    for source in sources:
        source = Path(source).expanduser()
        if not source.is_dir() or source.is_symlink():
            continue
        for directory, subdirs, files in os.walk(source, followlinks=False):
            scanned += 1
            if progress and (scanned == 1 or scanned % 25 == 0):
                progress(scanned, len(sources), str(directory))
            base = Path(directory)
            subdirs[:] = [name for name in subdirs if not (base / name).is_symlink()
                         and not getattr((base / name), 'is_junction', lambda: False)()]
            for name in files:
                match = re.match(r'^(.+?)@fetlife_', name, re.I)
                path = base / name
                if (not match or path.is_symlink() or not path.is_file()
                        or path.suffix.casefold() not in {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.avif', '.mp4', '.webm', '.mov', '.ogv'}):
                    continue
                user = match.group(1)
                if user in {'.', '..'} or re.search(r'[\\/:*?"<>|]', user):
                    continue
                resolved = path.resolve()
                if resolved in seen or root in resolved.parents:
                    continue
                seen.add(resolved)
                candidates.append((path, user))
    if not candidates:
        if progress:
            progress(scanned, len(sources), 'complete')
        return 0
    say(f'\n📦 Found {len(candidates)} FetLife file(s) in preview folders; destination: {root}')
    if input_fn('Move these into their account folders? [y/N]: ').strip().casefold() not in {'y', 'yes'}:
        say('↩️ Files left in place.')
        return 0
    from send2trash import send2trash
    records = read_history(history_path)
    moved = 0
    for index, (source, user) in enumerate(candidates, 1):
        try:
            folder = root / f'{user}@fetlife'
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / source.name
            number = 1
            while target.exists():
                target = folder / f'{Path(source.name).stem} ({number}){source.suffix}'
                number += 1
            say(f'📦 [{index}/{len(candidates)}] Moving {source.name} → {folder} (copy, verify, recycle original)')
            with source.open('rb') as reader, target.open('xb') as writer:
                shutil.copyfileobj(reader, writer, 1024 * 1024)
                writer.flush()
                os.fsync(writer.fileno())
            digest = hash_file(source)
            if target.stat().st_size != source.stat().st_size or hash_file(target) != digest:
                raise RuntimeError('Copy verification failed; both copies preserved')
            for record in list(records.values()):
                if (str(record.get('key', '')).casefold().startswith(user.casefold() + ':')
                        and record.get('file') == source.name and record.get('sha256') == digest):
                    updated = dict(record, file=target.name)
                    record_history(history_path, updated)
                    records[updated['key']] = updated
            send2trash(str(source))
            moved += 1
        except Exception as exc:
            say(f'⚠️ Could not move {source}: {exc}; any existing copies were preserved.')
    say(f'✅ Moved {moved}/{len(candidates)} files; originals went to the Recycle Bin.')
    return moved


def choose_extension(content_type, url, kind):
    mime = content_type.partition(";")[0].strip().lower()
    ext = EXTENSIONS.get(mime)
    if ext is None:
        ext = Path(unquote(urlsplit(url).path)).suffix.casefold()
    allowed = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif"} if kind == "pictures" else {".mp4", ".webm", ".mov", ".ogv"}
    return ext if ext in allowed else None


def download_media(context, media_urls, kind, user, item_id, details, folder, panel,
                   safe_filename, collision_path, ffmpeg="ffmpeg", ffprobe="ffprobe",
                   reject_hashes=None):
    errors = []
    for candidate in media_urls:
        url, hint = candidate if isinstance(candidate, tuple) else (candidate, "")
        if urlsplit(url).scheme != "https":
            continue
        if kind == "videos" and stream_source(url, hint):
            try:
                return download_stream(context, url, kind, user, item_id, details, folder, panel,
                                       safe_filename, collision_path, ffmpeg, ffprobe)
            except RuntimeError as exc:
                errors.append(str(exc))
                panel.log(f"⚠️ Stream candidate failed: {exc}")
                continue
        cookies = context.cookies([url])
        cookie = "; ".join(f"{c['name']}={c['value']}" for c in cookies)
        headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://fetlife.com/"}
        if cookie:
            headers["Cookie"] = cookie
        try:
            with urlopen(Request(url, headers=headers), timeout=60) as response:
                content_type = response.headers.get("Content-Type", "")
                if kind == "videos" and stream_source(response.url, content_type):
                    return download_stream(context, response.url, kind, user, item_id, details,
                                           folder, panel, safe_filename, collision_path, ffmpeg, ffprobe)
                ext = choose_extension(content_type, response.url, kind)
                if ext is None:
                    continue
                target = collision_path(folder / filename(user, kind, details.get("posted"), item_id,
                                                          details.get("title"), ext, safe_filename))
                part = collision_path(target.with_name(target.name + ".part"))
                digest = hashlib.sha256()
                size = 0
                with part.open("xb") as stream:
                    while True:
                        chunk = response.read(256 * 1024)
                        if not chunk:
                            break
                        stream.write(chunk)
                        digest.update(chunk)
                        size += len(chunk)
                        panel.transfer_progress(size, int(response.headers.get("Content-Length", "0") or 0),
                                                f"📥 {kind} {item_id}")
                    stream.flush()
                    os.fsync(stream.fileno())
                if size == 0:
                    raise RuntimeError("empty response")
                expected = response.headers.get("Content-Length")
                if expected and not response.headers.get("Content-Encoding"):
                    try:
                        expected_size = int(expected)
                    except ValueError:
                        expected_size = None
                    if expected_size is not None and size != expected_size:
                        raise RuntimeError(f"Incomplete response: received {size:,} of {expected_size:,} bytes; partial preserved at {part}")
                if kind == "pictures" and digest.hexdigest() in (reject_hashes or set()):
                    from send2trash import send2trash
                    send2trash(str(part))
                    errors.append("candidate matched a placeholder or picture already saved in this run")
                    panel.log("↪️ Skipped a placeholder or repeated image; checking another picture source.")
                    continue
                if kind == "videos":
                    verify_video_file(part, ffprobe)
                part.replace(target)  # target was collision-checked and did not exist
                return target, digest.hexdigest()
        except HTTPError as exc:
            if exc.code in (429, 403):
                raise RuntimeError(f"FetLife/CDN returned HTTP {exc.code}; stopping this run.") from exc
            panel.log(f"⚠️ Media candidate failed with HTTP {exc.code}; trying another source.")
        except (URLError, TimeoutError) as exc:
            panel.log(f"⚠️ Media candidate failed: {exc}")
    explanation = f" ({errors[-1]})" if errors else ""
    raise RuntimeError(f"No usable {kind} source was available for item {item_id}{explanation}.")


def process_kind(page, context, owner, owners, user, kind, links, folder, history_path, panel,
                 safe_filename, collision_path, max_items=None, ffmpeg="ffmpeg", ffprobe="ffprobe",
                 controls=None, top_off=False, metrics=None):
    metrics = metrics if metrics is not None else {'new': 0, 'known': 0, 'skipped': 0, 'failures': []}
    records = read_history(history_path)
    picture_counts = Counter(record.get("sha256") for record in records.values()
                             if ":pictures:" in record.get("key", ""))
    bad_picture_hashes = KNOWN_PLACEHOLDER_HASHES | {
        digest for digest, count in picture_counts.items() if digest and count >= 3}
    if kind == "pictures" and any(record.get("sha256") in bad_picture_hashes
                                   for record in records.values()):
        panel.log("🔄 Found cached placeholder pictures; those items will be fetched again.")
    run_picture_hashes = set()
    pending = list(links)
    random.shuffle(pending)
    if max_items:
        pending = pending[:max_items]
    remaining = set(pending)
    panel.set_total(len(pending), f"{kind.title()} • {user}")
    done = errors = 0
    videos_until_long_watch = random.randint(10, 20)
    while remaining:
        if controls and not controls.checkpoint(panel, 'next FetLife item'):
            raise JobStopped()
        current = random.choice(tuple(remaining))
        chain_length = random.randint(0, 15)
        for _ in range(chain_length + 1):
            if controls and not controls.checkpoint(panel, 'next FetLife item'):
                raise JobStopped()
            if current not in remaining:
                break
            remaining.remove(current)
            key = item_key(current, owners)
            assert key is not None
            cache_key = f"{owner.casefold()}:{kind}:{key[1]}"
            old = records.get(cache_key)
            already_saved = bool(old and
                                 (kind != "pictures" or old.get("sha256") not in bad_picture_hashes) and
                                 (old.get('status') == 'forbidden-category' or
                                  (top_off and old.get('sha256')) or
                                  verified(folder / old.get("file", ""), old.get("sha256", ""))))
            if already_saved:
                metrics['known'] += 1
                panel.log(f"↩️ Already recorded: {old.get('file') or key[1]}")
            else:
                observed = []
                def observe_video(response):
                    if response.status < 400:
                        mime = response.headers.get("content-type", "")
                        if video_source(response.url, mime):
                            observed.append((response.url, mime))
                        elif "json" in mime and (urlsplit(response.url).hostname or "").endswith("fetlife.com"):
                            try:
                                length = int(response.headers.get("content-length", "0") or 0)
                                if length < 2_000_000:
                                    observed.extend((url, "") for url in nested_video_urls(response.json()))
                            except (ValueError, TypeError, OSError):
                                pass
                if kind == "videos":
                    page.on("response", observe_video)
                try:
                    panel.draw_status(f"🎞️ Opening {kind} item {key[1]} • {len(links) - len(remaining)}/{len(links)}")
                    page.goto(current, wait_until="domcontentloaded", timeout=45000)
                    redirected = item_key(page.url, owners)
                    if redirected is None and item_key(current, owners) == key:
                        canonical = ITEM.fullmatch(urlsplit(page.url).path)
                        if canonical and (canonical.group(2), canonical.group(3)) == key:
                            owners.add(canonical.group(1))
                            redirected = item_key(page.url, owners)
                    if redirected != key:
                        raise RuntimeError("Item page redirected away from the member gallery; check login/access.")
                    if kind == "videos":
                        details, candidates = video_sources_from_page(page, observed, panel)
                    else:
                        details = media_details(page, kind)
                        candidates = details["urls"]
                    blocked_tag = forbidden_tag(details.get("tags", []))
                    if blocked_tag:
                        metrics['skipped'] += 1
                        panel.log(f"🚫 Skipped forbidden FetLife {kind[:-1]} tag '{blocked_tag}'; no media downloaded.")
                        record = {"key": cache_key, "file": "", "sha256": "",
                                  "source": current, "status": "forbidden-category",
                                  "tag": blocked_tag, "saved_at": datetime.now().isoformat(timespec="seconds")}
                        record_history(history_path, record)
                        records[cache_key] = record
                        done += 1
                        panel.advance_total()
                        continue
                    if not candidates and kind != "videos":
                        page.wait_for_timeout(1800)
                        details = media_details(page, kind)
                        candidates = details["urls"]
                    saved, digest = download_media(context, candidates, kind, user, key[1],
                                                   details, folder, panel, safe_filename, collision_path,
                                                   ffmpeg=ffmpeg, ffprobe=ffprobe,
                                                   reject_hashes=(bad_picture_hashes | run_picture_hashes)
                                                   if kind == "pictures" else None)
                    record = {"key": cache_key, "file": saved.name, "sha256": digest,
                              "source": current, "saved_at": datetime.now().isoformat(timespec="seconds")}
                    record_history(history_path, record)
                    records[cache_key] = record
                    metrics['new'] += 1
                    if kind == "pictures":
                        run_picture_hashes.add(digest)
                    panel.log(f"✅ Saved: \x1b[96m[{done + 1}/{len(pending)}]\x1b[0m {saved.name}")
                    if (kind == "pictures" and old and
                            old.get("sha256") in bad_picture_hashes):
                        stale = folder / old.get("file", "")
                        if stale != saved and verified(stale, old.get("sha256", "")):
                            try:
                                from send2trash import send2trash
                                send2trash(str(stale))
                                panel.log(f"♻️ Recycled the old placeholder: {stale.name}")
                            except Exception as exc:
                                panel.log(f"⚠️ Could not recycle old placeholder {stale.name}: {exc}")
                    if kind == "videos":
                        videos_until_long_watch -= 1
                        long_watch = videos_until_long_watch <= 0
                        if long_watch:
                            videos_until_long_watch = random.randint(10, 20)
                        watch_video(page, saved, panel, ffprobe, long_watch=long_watch,
                                    controls=controls)
                except Exception as exc:
                    errors += 1
                    metrics['failures'].append({'url': current, 'item_id': key[1], 'kind': kind, 'reason': str(exc)})
                    panel.log(f"⚠️ {kind} {key[1]}: {exc}")
                    if "HTTP 429" in str(exc) or "HTTP 403" in str(exc):
                        raise
                finally:
                    if kind == "videos":
                        page.remove_listener("response", observe_video)
            done += 1
            panel.advance_total()
            if remaining and not already_saved:
                delay = random.uniform(3.2, 9.0) if kind == "pictures" else random.uniform(1.2, 4.0)
                if random.random() < 0.12:
                    delay += random.uniform(1.0, 5.0)
                panel.wait(delay,
                           pump=lambda milliseconds: controlled_pump(page, controls, panel, milliseconds),
                           label=f"next {kind} item", title="FetLife Downloader")
            nxt = next_link(page, owners, kind) if remaining and not already_saved and current == page.url else None
            if not nxt or nxt not in remaining:
                break
            current = nxt
    return done, errors


def report_duplicate_images(folder, user, panel):
    """Report byte-identical images belonging to this account without changing history."""
    extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.avif'}
    prefix = f'{user}@fetlife_'.casefold()
    files = [path for path in folder.iterdir()
             if path.is_file() and not path.is_symlink()
             and path.name.casefold().startswith(prefix) and path.suffix.casefold() in extensions]
    sizes = Counter(path.stat().st_size for path in files)
    candidates = [path for path in files if sizes[path.stat().st_size] > 1]
    groups = {}
    panel.log(f'🔎 Checking {len(files)} account images for exact duplicates ({len(candidates)} same-size candidates).')
    for index, path in enumerate(candidates, 1):
        panel.transfer_progress(index, len(candidates), f'🖼️ Checking duplicate images {index}/{len(candidates)}')
        try:
            groups.setdefault(hash_file(path), []).append(path)
        except OSError as exc:
            panel.log(f'⚠️ Could not check {path.name}: {exc}')
    duplicates = [paths for paths in groups.values() if len(paths) > 1]
    for paths in duplicates:
        panel.log(f'♻️ Exact duplicate image group ({len(paths)} files):')
        for path in paths:
            panel.log(f'   {path.name}')
    panel.log(f'✅ Duplicate-image check finished: {len(duplicates)} exact duplicate groups. Files preserved.')
    return duplicates


def run(args, parent):
    """Entry point called by the main CLI for FetLife account URLs."""
    from playwright.sync_api import sync_playwright

    user_id, requested_kind = account_url_parts(args.url)
    vanity = VANITY.fullmatch(urlsplit(args.url).path) if user_id is None else None
    owner = user_id or vanity.group(1)
    profile_url = (f"https://fetlife.com/users/{user_id}" if user_id
                   else f"https://fetlife.com/{owner}")
    profile = (args.profile_dir or parent.APP_DATA_ROOT / "fetlife-browser-profile").expanduser().resolve()
    profile.mkdir(parents=True, exist_ok=True)
    say(f"🔐 FetLife browser profile: {profile}")
    with sync_playwright() as playwright:
        launch_args = ["--mute-audio"]
        if not args.headless:
            launch_args.append("--start-minimized")
        launch = {"user_data_dir": str(profile), "headless": args.headless,
                  "accept_downloads": False, "args": launch_args}
        if args.browser in ("chrome", "msedge"):
            launch["channel"] = args.browser
        if not args.headless:
            parent.protect_foreground_focus(profile)
        context = playwright.chromium.launch_persistent_context(**launch)
        try:
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(profile_url, wait_until="domcontentloaded", timeout=45000)
            if "login" in urlsplit(page.url).path.casefold():
                say("🔑 Please log in once in the opened FetLife browser, then press Enter here.")
                input()
                page.goto(profile_url, wait_until="domcontentloaded", timeout=45000)
            if "login" in urlsplit(page.url).path.casefold():
                raise RuntimeError("FetLife login is still required; no download was started.")
            user = (parent.safe_filename(vanity.group(1)) if vanity and vanity.group(1).casefold() != "users"
                    else username_from_page(page, owner, parent.safe_filename))
            args._fetlife_user = user
            gallery_urls = profile_gallery_urls(page, owner, profile_url)
            # A batch's confirmed Clips4Sale folder is not a FetLife destination.
            folder = account_library_root() / (parent.safe_filename(user) + '@fetlife')
            folder.mkdir(parents=True, exist_ok=True)
            history_path = parent.HISTORY_ROOT / "fetlife-downloads.jsonl"
            panel = parent.ProgressPanel()
            controls = parent.RunControls(allow_restart=False)
            if controls.start():
                panel.log('⌨️ Controls: P pauses; while paused use P=resume, F=finished, N=next job, Q=stop.')
            try:
                collections = requested_collections(args.url, owner, requested_kind)
                args._fetlife_category = (requested_kind or 'All Media').title()
                total_errors = 0
                total_found = 0
                args._fetlife_metrics = {'new': 0, 'known': 0, 'skipped': 0, 'failures': []}
                args._fetlife_checked = 0
                args._fetlife_total_errors = 0
                index = 0
                while index < len(collections):
                    if not controls.checkpoint(panel, 'next FetLife gallery'):
                        raise JobStopped()
                    kind, individual_links = collections[index]
                    if individual_links is None:
                        parent.set_console_title(f"FetLife v{parent.VERSION} — discovering {kind} for {user}")
                        links, owners = discover(page, gallery_urls[kind], owner, kind, panel,
                                                 args.max_scrolls, controls=controls)
                    else:
                        links = individual_links
                        owners = {owner}
                        panel.log(f"🎞️ Individual {kind[:-1]} selected; skipping gallery discovery.")
                    total_found += len(links)
                    args._fetlife_total_found = total_found
                    if links:
                        parent.set_console_title(f"FetLife v{parent.VERSION} — downloading {kind} for {user}")
                        done, errors = process_kind(page, context, owner, owners, user, kind, links, folder,
                                                    history_path, panel, parent.safe_filename,
                                                    parent.collision_path, args.max_clips,
                                                    ffmpeg=args.ffmpeg, ffprobe=args.ffprobe,
                                                    controls=controls,
                                                    top_off=bool(getattr(args, '_fetlife_prior_completed', False))
                                                    and not args.fresh, metrics=args._fetlife_metrics)
                        total_errors += errors
                        args._fetlife_checked += done
                        args._fetlife_total_errors = total_errors
                        panel.log(f"✅ {kind.title()}: {done} checked; {errors} errors.")
                    if index == 0 and requested_kind in {"pictures", "videos"}:
                        other = "videos" if kind == "pictures" else "pictures"
                        panel.close()  # release fixed status rows before asking in the console
                        parent.set_console_title(f"FetLife v{parent.VERSION} — choose {other} for {user}")
                        try:
                            with controls.suspend_input():
                                answer = input(f"\nAlso download {other} for {user}? [y/N]: ").strip().casefold()
                        except EOFError:
                            answer = ""
                        if answer in {"y", "yes"}:
                            collections.append((other, None))
                            panel = parent.ProgressPanel()
                    index += 1
                if not total_found:
                    raise RuntimeError("No picture or video links were found on this account; check the gallery URLs and browser login.")
                report_duplicate_images(folder, user, panel)
                panel.log(f"🌈 FetLife finished for {user}: {folder}")
                return 1 if total_errors else 0
            except JobStopped:
                args._fetlife_stopped = True
                args._fetlife_manual_caught_up = controls.finish_requested.is_set()
                args._fetlife_skip_requested = controls.skip_requested.is_set()
                if args._fetlife_manual_caught_up:
                    panel.log('✅ Marked this FetLife job caught up; the date will be saved in private history.')
                elif args._fetlife_skip_requested:
                    panel.log('⏭️ Skipping to the next job; this one stays resumable.')
                else:
                    panel.log('🛑 Stopped safely; this job stays resumable.')
                return 0
            finally:
                controls.close()
                panel.close()
        finally:
            context.close()
