"""Monthly JSONL command and response logging."""

from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
from typing import Any

DEFAULT_LOG_DIR = Path(r"C:\logs\google_home_cli")


def default_log_dir() -> Path:
    """Return the configured log directory, honoring GOOGLE_HOME_LOG_DIR."""
    env_dir = os.environ.get("GOOGLE_HOME_LOG_DIR")
    if env_dir:
        return Path(env_dir).expanduser()
    return DEFAULT_LOG_DIR


def monthly_log_path(log_dir: Path, when: datetime | None = None) -> Path:
    """Return the monthly JSONL log file path for the given timestamp."""
    ts = when or datetime.now().astimezone()
    return log_dir / f"google_home_cli_{ts:%Y-%m}.jsonl"


def append_log_entry(
    log_dir: Path,
    entry: dict[str, Any],
    when: datetime | None = None,
) -> Path:
    """Append a single UTF-8 JSON object line to the current month's log file."""
    ts = when or datetime.now().astimezone()
    log_dir.mkdir(parents=True, exist_ok=True)
    path = monthly_log_path(log_dir, ts)
    record = {"timestamp": ts.isoformat(timespec="milliseconds"), **entry}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return path
