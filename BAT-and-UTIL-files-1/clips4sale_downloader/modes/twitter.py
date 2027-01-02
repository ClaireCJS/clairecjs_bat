"""Download media attached to visible X/Twitter posts with a reusable login."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit, unquote
from urllib.request import Request, urlopen

from modes import fetlife
from modes.organize import choose_accounts_root


HOSTS = {'x.com', 'www.x.com', 'twitter.com', 'www.twitter.com'}
PROFILE = re.compile(r'^/([A-Za-z0-9_]{1,15})(?:/(media|photos|videos))?/?$', re.I)
POST = re.compile(r'^/([A-Za-z0-9_]{1,15})/status/(\d+)(?:/(photo|video)/\d+)?/?$', re.I)
SHARED_POST = re.compile(r'^/i/status/(\d+)/?$', re.I)
PHOTO_HOST = 'pbs.twimg.com'
VIDEO_HOST = 'video.twimg.com'
PHOTO_EXTS = {'.jpg', '.jpeg', '.png', '.webp', '.avif'}
VIDEO_EXTS = {'.mp4', '.webm', '.mov'}


def url_parts(url: str) -> tuple[str | None, str, str | None]:
    """Parse an x.com or twitter.com URL into (handle, kind, post_id)."""
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or (parsed.hostname or '').casefold() not in HOSTS:
        raise ValueError('Use an HTTPS x.com or twitter.com profile, media gallery, or post URL.')
    if match := POST.fullmatch(parsed.path):
        return match.group(1), (match.group(3) or 'post').casefold(), match.group(2)
    if match := SHARED_POST.fullmatch(parsed.path):
        return None, 'post', match.group(1)
    if match := PROFILE.fullmatch(parsed.path):
        kind = (match.group(2) or 'all').casefold()
        return match.group(1), {'media': 'all'}.get(kind, kind), None
    raise ValueError('Use an X/Twitter profile, /media, /photos, /videos, or /status/ID URL.')


def identity(url: str) -> str:
    """Return the canonical normalized job scope key for a Twitter/X URL."""
    handle, kind, post_id = url_parts(url)
    if post_id:
        return f'twitter:post:{post_id}:{kind}'
    return f'twitter:{(handle or "").casefold()}:{kind}'


def top_off_posts(posts: list[str], seen_ids: set[str], enabled: bool) -> list[str]:
    """A completed scan stays caught up even when its downloaded files are gone."""
    return [post_id for post_id in posts if post_id not in seen_ids] if enabled else posts


def gallery_url(handle: str) -> str:
    """Build the media timeline URL for handle."""
    return f'https://x.com/{handle}/media'


def post_url(handle: str, post_id: str) -> str:
    """Build the status post URL for handle and post_id."""
    return f'https://x.com/{handle}/status/{post_id}'


def photo_url(url: str) -> tuple[str, str] | None:
    """Select X's original-size version of a media image, once per media ID."""
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or (parsed.hostname or '').casefold() != PHOTO_HOST:
        return None
    if not parsed.path.startswith('/media/'):
        return None
    media_id = Path(parsed.path).name.split('.')[0]
    query = parse_qs(parsed.query)
    query['name'] = ['orig']
    canonical = urlunsplit((parsed.scheme, parsed.netloc, parsed.path,
                           urlencode({key: values[0] for key, values in query.items()}), ''))
    return media_id, canonical


def video_url(url: str) -> bool:
    """Return True when url points to a Twitter video stream or MP4."""
    parsed = urlsplit(url)
    return (parsed.scheme == 'https' and (parsed.hostname or '').casefold() == VIDEO_HOST and
            Path(parsed.path).suffix.casefold() in VIDEO_EXTS | {'.m3u8', '.mpd'})


def video_rank(url: str) -> tuple[int, int, int]:
    """Score a Twitter video URL by embedded resolution for best-quality selection."""
    path = urlsplit(url).path
    match = re.search(r'/(\d{2,4})x(\d{2,4})/', path)
    pixels = int(match.group(1)) * int(match.group(2)) if match else 0
    stream = Path(path).suffix.casefold() in {'.m3u8', '.mpd'}
    return (0 if stream else 1, pixels, len(path))


def posted_stamp(raw: str | None, post_id: str) -> str:
    """Format a Twitter post timestamp as YYYYMMDDHHMM."""
    try:
        if raw:
            return datetime.fromisoformat(raw.replace('Z', '+00:00')).strftime('%Y%m%d%H%M')
        # X's snowflake ID embeds creation time; use it when <time> is absent.
        milliseconds = (int(post_id) >> 22) + 1288834974657
        return datetime.fromtimestamp(milliseconds / 1000, tz=timezone.utc).strftime('%Y%m%d%H%M')
    except (ValueError, OverflowError, OSError):
        return 'unknown-date'


def filename(handle: str, kind: str, posted: str | None, post_id: str,
             asset_id: str, title: str, extension: str, safe_filename) -> str:
    """Build the canonical Twitter/X media filename."""
    role = 'video_' if kind == 'video' else ''
    title = re.sub(r'\s+', ' ', title or 'Post').strip()
    title = title.replace('_', ' - ')
    title = safe_filename(title)[:90]
    asset_id = safe_filename(str(asset_id))[:40]
    return f'{safe_filename(handle)}@twitter_{role}{posted_stamp(posted, post_id)}_{post_id}_{asset_id}_{title}{extension}'


def post_ids_on_page(page, handle: str) -> list[str]:
    """Collect status post IDs currently rendered in the timeline DOM."""
    hrefs = page.evaluate("""() => Array.from(document.querySelectorAll('article a[href*="/status/"]'),
        a => a.href)""")
    ids = []
    for href in hrefs:
        match = POST.fullmatch(urlsplit(href).path)
        if match and match.group(1).casefold() == handle.casefold() and match.group(2) not in ids:
            ids.append(match.group(2))
    return ids


def discover(page, handle: str, panel, controls, known_posts: set[str],
             *, max_scrolls: int, incremental: bool) -> list[str]:
    """Scroll an X media timeline, stopping at known_posts when incremental."""
    url = gallery_url(handle)
    panel.log(f'🔎 Opening X media timeline: {url}')
    page.goto(url, wait_until='domcontentloaded', timeout=60000)
    found = []
    seen = set()
    stable = 0
    previous_height = None
    known_streak = 0
    for scroll in range(max_scrolls):
        if not controls.checkpoint(panel, 'X media scroll'):
            raise fetlife.JobStopped()
        current = post_ids_on_page(page, handle)
        for post_id in current:
            if post_id in seen:
                continue
            seen.add(post_id)
            found.append(post_id)
            known_streak = known_streak + 1 if post_id in known_posts else 0
        height, bottom = page.evaluate("""() => [document.scrollingElement?.scrollHeight || 0,
            window.scrollY + window.innerHeight >= (document.scrollingElement?.scrollHeight || 0) - 10]""")
        panel.transfer_progress(len(found), 0, f'🔎 X media: {len(found)} posts; scroll {scroll + 1}')
        if incremental and known_streak >= 12:
            panel.log('🧭 Reached 12 previously checked posts; ending this new-media scan.')
            break
        stable = stable + 1 if bottom and height == previous_height else 0
        if stable >= 5:
            break
        previous_height = height
        page.evaluate('window.scrollBy(0, Math.max(500, window.innerHeight * 0.85))')
        panel.wait(random.uniform(2.5, 5.5),
                   pump=lambda ms: fetlife.controlled_pump(page, controls, panel, ms),
                   label='X media scroll', title='Twitter Downloader')
    else:
        raise RuntimeError(f'X media timeline did not settle within {max_scrolls} scrolls.')
    if not found:
        raise RuntimeError('No media posts appeared. Check login, sensitive-media settings, or profile access.')
    panel.log(f'✅ Found {len(found)} media posts for @{handle}.')
    return found


def details_from_post(page, post_id: str) -> dict:
    """Extract post text, timestamp, image URLs, and video URLs from a post page."""
    return page.evaluate("""id => {
      const articles = Array.from(document.querySelectorAll('article'));
      const article = articles.find(a => Array.from(a.querySelectorAll('a[href*="/status/"]'))
        .some(link => link.href.includes('/status/' + id))) || articles[0];
      if (!article) return {text:'', posted:'', photos:[], videos:[], handle:''};
      const photos = Array.from(article.querySelectorAll('img[src*="pbs.twimg.com/media/"]'))
        .map(img => img.currentSrc || img.src);
      const videos = Array.from(article.querySelectorAll('video[src]'))
        .map(video => video.currentSrc || video.src).filter(Boolean);
      const profile = article.querySelector('a[href^="/"][role="link"]')?.getAttribute('href') || '';
      return {text: article.querySelector('[data-testid="tweetText"]')?.innerText || '',
        posted: article.querySelector('time')?.getAttribute('datetime') || '',
        photos, videos, handle: profile.split('/').filter(Boolean)[0] || ''};
    }""", str(post_id))


def video_candidates(page, observed: set[str], details: dict) -> list[str]:
    """Combine network-observed and DOM-extracted Twitter video URLs."""
    candidates = set(observed)
    candidates.update(url for url in details.get('videos', []) if video_url(url))
    if not candidates:
        try:
            video = page.locator('article video').first
            if video.count():
                video.evaluate("v => { v.muted = true; v.defaultMuted = true; v.volume = 0; "
                               "const p = v.play(); if (p?.catch) p.catch(() => {}); }")
                page.wait_for_timeout(1200)
                video.evaluate('v => { v.muted = true; v.volume = 0; v.pause(); }')
        except Exception:
            pass
    return sorted((url for url in candidates if video_url(url)), key=video_rank, reverse=True)


def verify_image(path: Path):
    """Verify a downloaded image decodes cleanly with Pillow."""
    from PIL import Image
    with Image.open(path) as picture:
        if picture.width < 64 or picture.height < 64:
            raise RuntimeError('Image is too small to be an original post image.')
        picture.verify()


def extension(content_type: str, url: str, kind: str) -> str | None:
    """Determine output file extension from content_type, URL, or media kind."""
    mime = content_type.partition(';')[0].strip().casefold()
    mapping = {'image/jpeg': '.jpg', 'image/png': '.png', 'image/webp': '.webp',
               'image/avif': '.avif', 'video/mp4': '.mp4', 'video/webm': '.webm',
               'video/quicktime': '.mov'}
    ext = mapping.get(mime)
    if not ext:
        query_format = parse_qs(urlsplit(url).query).get('format', [''])[0].casefold()
        ext = '.' + query_format if query_format else Path(urlsplit(url).path).suffix.casefold()
    allowed = PHOTO_EXTS if kind == 'photo' else VIDEO_EXTS
    return ext if ext in allowed else None


def download_asset(context, url: str, kind: str, handle: str, post_id: str,
                   asset_id: str, details: dict, folder: Path, panel, parent) -> tuple[Path, str]:
    """Download, verify, and hash a single Twitter/X photo or video asset."""
    cookies = context.cookies([url])
    headers = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://x.com/'}
    if cookies:
        headers['Cookie'] = '; '.join(f"{item['name']}={item['value']}" for item in cookies)
    suffix = Path(urlsplit(url).path).suffix.casefold()
    if kind == 'video' and suffix in {'.m3u8', '.mpd'}:
        executable = shutil.which(parent._twitter_ffmpeg)
        if not executable:
            raise RuntimeError('ffmpeg is required for X video streams.')
        target = parent.collision_path(folder / filename(handle, kind, details.get('posted'),
            post_id, asset_id, details.get('text', ''), '.mp4', parent.safe_filename))
        part = parent.collision_path(target.with_name(target.name + '.part'))
        header_text = ''.join(f'{key}: {value}\r\n' for key, value in headers.items())
        command = [executable, '-hide_banner', '-loglevel', 'error', '-nostdin',
                   '-headers', header_text, '-i', url, '-c', 'copy', '-f', 'mp4', str(part)]
        try:
            with subprocess.Popen(command, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                  text=True, encoding='utf-8', errors='replace') as process:
                messages = []
                reader = threading.Thread(target=lambda: messages.extend(process.stderr), daemon=True)
                reader.start()
                while process.poll() is None:
                    size = part.stat().st_size if part.exists() else 0
                    panel.draw_status(f'📥 X stream {post_id}: {size / 1048576:.1f} MB')
                    time.sleep(1)
                reader.join(timeout=2)
                message = ''.join(messages)[-500:]
                if process.returncode:
                    raise RuntimeError(f'ffmpeg failed: {message}')
            fetlife.verify_video_file(part, parent._twitter_ffprobe)
            part.replace(target)
            return target, fetlife.hash_file(target)
        except BaseException:
            raise  # Keep the .part file for recovery/inspection.
    with urlopen(Request(url, headers=headers), timeout=60) as response:
        if response.status in {403, 429}:
            raise RuntimeError(f'X/CDN returned HTTP {response.status}; stopping this run.')
        ext = extension(response.headers.get('Content-Type', ''), response.url, kind)
        if not ext:
            raise RuntimeError('CDN response was not a supported media file.')
        target = parent.collision_path(folder / filename(handle, kind, details.get('posted'),
            post_id, asset_id, details.get('text', ''), ext, parent.safe_filename))
        part = parent.collision_path(target.with_name(target.name + '.part'))
        digest = hashlib.sha256()
        size = 0
        with part.open('xb') as stream:
            while chunk := response.read(256 * 1024):
                stream.write(chunk)
                digest.update(chunk)
                size += len(chunk)
                panel.transfer_progress(size, int(response.headers.get('Content-Length', '0') or 0),
                                        f'📥 X {kind} {post_id}')
            stream.flush()
            os.fsync(stream.fileno())
        if not size:
            raise RuntimeError('Empty CDN response; partial preserved.')
        expected = response.headers.get('Content-Length')
        if expected and not response.headers.get('Content-Encoding') and size != int(expected):
            raise RuntimeError(f'Incomplete CDN response ({size}/{expected}); partial preserved.')
        if kind == 'photo':
            verify_image(part)
        else:
            fetlife.verify_video_file(part, parent._twitter_ffprobe)
        part.replace(target)
        return target, digest.hexdigest()


def report_duplicates(folder: Path, handle: str, panel):
    """Scan folder and report exact SHA-256 duplicate Twitter/X images."""
    images = [path for path in folder.iterdir() if path.is_file() and
              path.name.casefold().startswith(f'{handle}@twitter_'.casefold()) and
              path.suffix.casefold() in PHOTO_EXTS]
    sizes = Counter(path.stat().st_size for path in images)
    groups = {}
    for image in images:
        if sizes[image.stat().st_size] > 1:
            groups.setdefault(fetlife.hash_file(image), []).append(image.name)
    duplicates = [group for group in groups.values() if len(group) > 1]
    panel.log(f'🔎 X image check: {len(images)} files; {len(duplicates)} exact duplicate groups (preserved).')
    for group in duplicates[:20]:
        panel.log('♻️ Duplicate images: ' + ' | '.join(group[:3]))


def run(args, parent) -> int:
    """Visit visible post pages, download verified media, and retain item history."""
    from playwright.sync_api import sync_playwright
    handle, mode, individual_id = url_parts(args.url)
    profile = (args.profile_dir or parent.APP_DATA_ROOT / 'twitter-browser-profile').expanduser().resolve()
    profile.mkdir(parents=True, exist_ok=True)
    parent._twitter_ffmpeg = args.ffmpeg
    parent._twitter_ffprobe = args.ffprobe
    panel = None
    controls = parent.RunControls(allow_restart=False)
    history_path = parent.HISTORY_ROOT / 'twitter-downloads.jsonl'
    records = fetlife.read_history(history_path)
    args._twitter_metrics = {'new': 0, 'known': 0, 'skipped': 0, 'failures': []}
    errors = 0
    checked = 0
    try:
        with sync_playwright() as playwright:
            launch = {'user_data_dir': str(profile), 'headless': args.headless,
                      'accept_downloads': False,
                      'args': ['--mute-audio'] + ([] if args.headless else ['--start-minimized'])}
            if args.browser in {'chrome', 'msedge'}:
                launch['channel'] = args.browser
            if not args.headless:
                parent.protect_foreground_focus(profile)
            context = playwright.chromium.launch_persistent_context(**launch)
            try:
                page = context.pages[0] if context.pages else context.new_page()
                target = (post_url(handle, individual_id) if individual_id and handle
                          else args.url if individual_id else gallery_url(handle))
                page.goto(target, wait_until='domcontentloaded', timeout=60000)
                if '/i/flow/login' in page.url or '/login' in urlsplit(page.url).path:
                    if args.headless:
                        raise RuntimeError('X login is required; rerun headed to sign in once.')
                    print('🔑 Log in in the X browser, then press Enter when ready (up to 10 minutes).', flush=True)
                    import msvcrt
                    deadline = time.monotonic() + 3600
                    while time.monotonic() < deadline:
                        if msvcrt.kbhit():
                            key = msvcrt.getwch()
                            if key in ('\r', '\n'):
                                break
                        time.sleep(0.2)
                    else:
                        raise RuntimeError('Timed out after 60 minutes waiting for X login; browser profile is preserved.')
                    page.goto(target, wait_until='domcontentloaded', timeout=60000)
                if '/i/flow/login' in page.url or '/login' in urlsplit(page.url).path:
                    raise RuntimeError('X login is still required; no media was downloaded.')
                if handle is None:
                    details = details_from_post(page, individual_id)
                    handle = details.get('handle') or None
                    if not handle:
                        raise RuntimeError('Could not identify the author of this shared post.')
                args._twitter_handle = handle
                args._twitter_category = mode.title()
                account_root = choose_accounts_root()
                if account_root is None:
                    raise RuntimeError('Accounts destination was not selected.')
                folder = account_root / f'{parent.safe_filename(handle)}@twitter'
                folder.mkdir(parents=True, exist_ok=True)
                panel = parent.ProgressPanel()
                if controls.start():
                    panel.log('⌨️ P pauses; then P=resume, F=finished, N=next job, Q=stop.')
                if individual_id:
                    posts = [individual_id]
                else:
                    known = {key.split(':')[1] for key, record in records.items()
                             if key.startswith(handle.casefold() + ':') and
                             key.endswith(':seen:' + ('all' if mode == 'all' else mode)) and record.get('status') == 'seen'}
                    if mode == 'all':
                        photos_seen = {key.split(':')[1] for key, record in records.items()
                                       if key.startswith(handle.casefold() + ':') and key.endswith(':seen:photos') and record.get('status') == 'seen'}
                        videos_seen = {key.split(':')[1] for key, record in records.items()
                                       if key.startswith(handle.casefold() + ':') and key.endswith(':seen:videos') and record.get('status') == 'seen'}
                        known |= photos_seen & videos_seen
                    incremental = bool(getattr(args, '_twitter_prior_completed', False)) and not args.fresh
                    posts = discover(page, handle, panel, controls, known,
                                     max_scrolls=args.max_scrolls,
                                     incremental=incremental)
                    if incremental:
                        args._twitter_metrics['known'] += sum(post_id in known for post_id in posts)
                        posts = top_off_posts(posts, known, True)
                        panel.log(f'🧭 Top-off: {len(posts)} new or previously failed posts; '
                                  f'{len(known)} completed post IDs retained in private history.')
                if args.max_clips:
                    posts = posts[:args.max_clips]
                args._twitter_total_found = len(posts)
                panel.set_total(len(posts) * (2 if mode == 'all' else 1), f'Twitter • @{handle}')
                long_watch_after = random.randint(10, 20)
                passes = ['photos', 'videos'] if mode == 'all' else [mode]
                for pass_kind in passes:
                  pass_posts = list(posts)
                  random.shuffle(pass_posts)
                  panel.log(f'📚 Starting {pass_kind} pass for @{handle} ({len(pass_posts)} posts).')
                  for index, post_id in enumerate(pass_posts, 1):
                    if not controls.checkpoint(panel, 'next X post'):
                        raise fetlife.JobStopped()
                    panel.log(f'🎬 [{index}/{len(posts)}] @{handle}/status/{post_id}')
                    observed = set()
                    def observe(response):
                        if response.status < 400 and video_url(response.url):
                            observed.add(response.url)
                    page.on('response', observe)
                    try:
                        page.goto(post_url(handle, post_id), wait_until='domcontentloaded', timeout=60000)
                        details = details_from_post(page, post_id)
                        tags = re.findall(r'#([A-Za-z][A-Za-z0-9_]*)', details.get('text', ''))
                        forbidden = fetlife.forbidden_tag(tags)
                        if forbidden:
                            args._twitter_metrics['skipped'] += 1
                            panel.log(f'🚫 Skipped forbidden tag {forbidden} in post {post_id}.')
                            seen = {'key': f'{handle.casefold()}:{post_id}:seen:{pass_kind}',
                                    'status': 'seen', 'source': post_url(handle, post_id),
                                    'saved_at': datetime.now().isoformat(timespec='seconds')}
                            fetlife.record_history(history_path, seen)
                            records[seen['key']] = seen
                            continue
                        photos = dict(filter(None, (photo_url(url) for url in details.get('photos', []))))
                        videos = video_candidates(page, observed, details)
                        if pass_kind in {'photos', 'photo'}:
                            videos = []
                        elif pass_kind in {'videos', 'video'}:
                            photos = {}
                        if not photos and not videos:
                            raise RuntimeError('No downloadable post media was visible.')
                        assets = [('photo', media_id, url) for media_id, url in photos.items()] if pass_kind in {'photos', 'photo', 'post'} else []
                        if videos and pass_kind in {'videos', 'video', 'post'}:
                            assets.append(('video', 'video', videos[0]))
                        if args.dry_run:
                            panel.log(f'📝 Dry run: {len(assets)} media item(s) visible on post {post_id}.')
                            continue
                        post_errors = 0
                        for kind, asset_id, url in assets:
                            key = f'{handle.casefold()}:{post_id}:{kind}:{asset_id}'
                            old = records.get(key)
                            if old and ((getattr(args, '_twitter_prior_completed', False) and not args.fresh)
                                        or fetlife.verified(folder / old.get('file', ''), old.get('sha256', ''))):
                                args._twitter_metrics['known'] += 1
                                panel.log(f"↩️ Already recorded: {old.get('file', asset_id)}")
                                continue
                            try:
                                saved, digest = download_asset(context, url, kind, handle, post_id,
                                                               asset_id, details, folder, panel, parent)
                                record = {'key': key, 'file': saved.name, 'sha256': digest,
                                          'source': post_url(handle, post_id),
                                          'saved_at': datetime.now().isoformat(timespec='seconds')}
                                fetlife.record_history(history_path, record)
                                records[key] = record
                                args._twitter_metrics['new'] += 1
                                panel.log(f'✅ Saved: {saved.name} at {parent.clock_stamp()}')
                                if kind == 'video':
                                    long_watch_after -= 1
                                    long_watch = long_watch_after <= 0
                                    if long_watch:
                                        long_watch_after = random.randint(10, 20)
                                    fetlife.watch_video(page, saved, panel, args.ffprobe,
                                                        long_watch=long_watch, controls=controls)
                            except (HTTPError, URLError, RuntimeError, OSError) as exc:
                                post_errors += 1
                                args._twitter_metrics['failures'].append({'url': post_url(handle, post_id), 'kind': kind, 'reason': str(exc)})
                                panel.log(f'⚠️ {kind} {post_id}: {exc}')
                                if isinstance(exc, HTTPError) and exc.code in {403, 429}:
                                    raise
                        if not post_errors:
                            seen = {'key': f'{handle.casefold()}:{post_id}:seen:{pass_kind}', 'status': 'seen',
                                    'source': post_url(handle, post_id),
                                    'saved_at': datetime.now().isoformat(timespec='seconds')}
                            fetlife.record_history(history_path, seen)
                            records[seen['key']] = seen
                        errors += post_errors
                    except (HTTPError, URLError, RuntimeError, OSError) as exc:
                        errors += 1
                        args._twitter_metrics['failures'].append({'url': post_url(handle, post_id), 'kind': pass_kind, 'reason': str(exc)})
                        panel.log(f'⚠️ Post {post_id}: {exc}')
                        if isinstance(exc, HTTPError) and exc.code in {403, 429}:
                            raise
                    finally:
                        page.remove_listener('response', observe)
                        checked += 1
                        args._twitter_checked = checked
                        args._twitter_errors = errors
                        panel.advance_total()
                        panel.log(f'📊 @{handle}: {checked - errors} successful posts, {errors} errors so far.')
                    if index < len(pass_posts):
                        delay = random.uniform(3.2, 9.0)
                        panel.wait(delay,
                                   pump=lambda ms: fetlife.controlled_pump(page, controls, panel, ms),
                                   label='next X post', title='Twitter Downloader')
                if not args.dry_run:
                    report_duplicates(folder, handle, panel)
                panel.log(f'🌈 Twitter finished for @{handle}: {folder}')
                args._twitter_total_found = len(posts)
                return 1 if errors else 0
            finally:
                context.close()
    except fetlife.JobStopped:
        args._twitter_stopped = True
        args._twitter_manual_caught_up = controls.finish_requested.is_set()
        args._twitter_skip_requested = controls.skip_requested.is_set()
        (panel.log if panel else print)('✅ Marked Twitter job caught up.' if args._twitter_manual_caught_up else
                  '⏭️ Skipping Twitter job; it stays resumable.' if args._twitter_skip_requested else
                  '🛑 Stopped safely; Twitter job stays resumable.')
        return 0
    finally:
        controls.close()
        if panel is not None:
            panel.close()
