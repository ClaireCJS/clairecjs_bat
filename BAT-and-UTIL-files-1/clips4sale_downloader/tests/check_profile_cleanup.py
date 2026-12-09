"""Deterministic checks for disposable browser-run profile housekeeping."""
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clip4sale_preview_downloader as d


base = Path(tempfile.mkdtemp(prefix="c4sdl-profile-cleanup-"))
root = base / ".browser-profile-runs"
root.mkdir()
database = base / "history.db"
state = base / "cleanup-state.json"
now = datetime(2026, 12, 8, 12, 0, 0)

with sqlite3.connect(database) as connection:
    connection.execute("CREATE TABLE run_history(run_id TEXT, status TEXT)")
    connection.execute("INSERT INTO run_history VALUES('finished-run', 'complete-with-errors')")


def make_profile(name, *, created, run_id=None, lock=False):
    profile = root / name
    profile.mkdir()
    marker = {
        "run_id": run_id,
        "created_at": created.isoformat(timespec="seconds"),
        "owner_pid": 999999999,
    }
    (profile / d.PROFILE_RUN_MARKER).write_text(json.dumps(marker), encoding="utf-8")
    if lock:
        (profile / "SingletonLock").write_text("stale", encoding="utf-8")
    return profile


completed = make_profile("run-999999991-completed", created=now - timedelta(hours=2),
                         run_id="finished-run")
old = make_profile("run-999999992-old", created=now - timedelta(days=22), lock=True)
recent = make_profile("run-999999993-recent", created=now - timedelta(days=2))
browser_live = make_profile("run-999999994-browser", created=now - timedelta(days=30))
downloader_live = make_profile(f"run-{os.getpid()}-downloader", created=now - timedelta(days=30))

recycled = []


def fake_recycle(path):
    recycled.append(Path(path).name)


result = d.cleanup_browser_profile_runs(
    {"browser_profile_cleanup": {"enabled": True, "interval_hours": 24,
                                 "maximum_age_days": 21}},
    force=True, now=now, root=root, database_path=database, state_path=state,
    process_uses_profile=lambda profile: profile == browser_live,
    recycle=fake_recycle, status=lambda _message: None,
)

assert set(recycled) == {completed.name, old.name}, recycled
assert set(result["recycled"]) == set(recycled)
reasons = {row["name"]: row["reason"] for row in result["retained"]}
assert reasons[recent.name] == "recent-incomplete"
assert reasons[browser_live.name] == "browser-running"
assert reasons[downloader_live.name] == "downloader-running"

second = d.cleanup_browser_profile_runs(
    {"browser_profile_cleanup": {"enabled": True, "interval_hours": 24,
                                 "maximum_age_days": 21}},
    now=now + timedelta(hours=1), root=root, database_path=database, state_path=state,
    process_uses_profile=lambda _profile: False, recycle=fake_recycle,
    status=lambda _message: None,
)
assert second["ran"] is False and second["reason"] == "not-due"
print("Browser-run cleanup age, completion, active-process and interval checks passed")
