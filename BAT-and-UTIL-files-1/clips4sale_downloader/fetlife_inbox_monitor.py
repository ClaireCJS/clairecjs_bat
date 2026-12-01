"""Monitor the logged-in FetLife inbox for new message links.

This is read-only: it never sends, deletes, marks, or replies to messages.
The monitor uses the same persistent FetLife browser profile as the downloader
unless --profile-dir is supplied. Use --once for a single check, or leave the
monitor running with --interval for polling.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from datetime import datetime
from urllib.parse import urljoin, urlsplit

VERSION = "0.1.0"
APP_DATA_ROOT = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming")) / "Clips4SaleDownloader"
DEFAULT_PROFILE = APP_DATA_ROOT / "fetlife-browser-profile"
STATE_PATH = APP_DATA_ROOT / "fetlife-inbox-monitor.json"
DEFAULT_INBOX = "https://fetlife.com/inbox"


def load_state(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {"seen": {}}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {"seen": {}}


def save_state(path: Path, state: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".part")
    temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def extract_messages(page, inbox_url: str) -> list[dict]:
    """Extract likely inbox conversation links and visible labels."""
    rows = page.evaluate("""() => Array.from(document.querySelectorAll('a[href]')).map(a => ({
        href: a.href, text: (a.innerText || a.textContent || '').trim(),
        time: a.closest('article,li,tr')?.querySelector('time')?.dateTime || ''
    }))""")
    messages = {}
    for row in rows:
        href = urljoin(inbox_url, row.get("href", ""))
        parsed = urlsplit(href)
        if parsed.scheme != "https" or parsed.hostname not in {"fetlife.com", "www.fetlife.com"}:
            continue
        path = parsed.path.rstrip("/")
        if not re.search(r"/(messages?|conversations?|inbox)/", path, re.I):
            continue
        if href.rstrip("/") == inbox_url.rstrip("/"):
            continue
        key = hashlib.sha256(href.split("#", 1)[0].encode()).hexdigest()[:24]
        messages[key] = {"id": key, "url": href.split("#", 1)[0],
                         "label": re.sub(r"\s+", " ", row.get("text", "")).strip()[:240],
                         "time": row.get("time", "")}
    return list(messages.values())


def check_once(page, inbox_url: str, state: dict) -> int:
    page.goto(inbox_url, wait_until="domcontentloaded", timeout=45000)
    if "login" in urlsplit(page.url).path.casefold():
        raise RuntimeError("FetLife login is required in the reusable browser profile.")
    messages = extract_messages(page, inbox_url)
    seen = state.setdefault("seen", {})
    new = [item for item in messages if item["id"] not in seen]
    now = datetime.now().isoformat(timespec="seconds")
    for item in messages:
        seen[item["id"]] = {"url": item["url"], "label": item["label"],
                             "time": item["time"], "first_seen": seen.get(item["id"], {}).get("first_seen", now),
                             "last_seen": now}
    state["last_check"] = now
    state["last_url"] = page.url
    for item in new:
        print(f"🔔 New FetLife inbox item: {item['label'] or '(unlabeled)'}")
        print(f"   {item['url']}")
    print(f"📬 Inbox checked: {len(messages)} conversations; {len(new)} new.")
    return len(new)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    parser.add_argument("--once", action="store_true", help="Check once and exit")
    parser.add_argument("--interval", type=float, default=300, help="Polling interval in seconds (default: 300)")
    parser.add_argument("--url", default=DEFAULT_INBOX, help="Inbox URL")
    parser.add_argument("--profile-dir", type=Path, help="Reusable FetLife browser profile")
    parser.add_argument("--state", type=Path, default=STATE_PATH, help="Portable seen-message state JSON")
    parser.add_argument("--headless", action="store_true", help="Run without showing the browser")
    args = parser.parse_args(argv)
    if args.interval <= 0:
        parser.error("--interval must be greater than zero")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        print(f"Playwright is required: {exc}", file=sys.stderr)
        return 1
    profile = (args.profile_dir or DEFAULT_PROFILE).expanduser().resolve()
    profile.mkdir(parents=True, exist_ok=True)
    state = load_state(args.state.expanduser().resolve())
    print(f"🌈 FetLife inbox monitor v{VERSION}")
    print(f"🔐 Browser profile: {profile}")
    print(f"💾 Seen-message state: {args.state.expanduser().resolve()}")
    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile), headless=args.headless, args=["--mute-audio"])
        try:
            page = context.pages[0] if context.pages else context.new_page()
            while True:
                try:
                    check_once(page, args.url, state)
                    save_state(args.state.expanduser().resolve(), state)
                except Exception as exc:
                    print(f"⚠️ Inbox check failed: {exc}", file=sys.stderr)
                    if args.once:
                        return 1
                if args.once:
                    return 0
                print(f"⏳ Next inbox check in {args.interval:.0f}s.")
                time.sleep(args.interval)
        finally:
            context.close()


if __name__ == "__main__":
    raise SystemExit(main())
