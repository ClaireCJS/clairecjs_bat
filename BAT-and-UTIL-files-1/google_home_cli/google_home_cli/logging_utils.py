"""Monthly JSONL and human-readable .log command/response logging."""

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


def monthly_text_log_path(log_dir: Path, when: datetime | None = None) -> Path:
    """Return the monthly human-readable .log file path for the given timestamp."""
    ts = when or datetime.now().astimezone()
    return log_dir / f"google_home_cli_{ts:%Y-%m}.log"


def format_text_log_entry(timestamp_iso: str, entry: dict[str, Any]) -> str:
    """Format a single command/response record as a readable text block."""
    status = str(entry.get("status", "unknown")).upper()
    exit_code = entry.get("exit_code", "?")
    duration_ms = entry.get("duration_ms", "?")
    lang = entry.get("lang", "")
    query = entry.get("query", "")
    response_text = entry.get("response_text")
    error = entry.get("error")
    html_bytes = entry.get("response_html_bytes", 0)

    header_bits = [f"exit={exit_code}", f"{duration_ms}ms"]
    if lang:
        header_bits.append(f"lang={lang}")
    if html_bytes:
        header_bits.append(f"html={html_bytes}B")

    lines = [
        f"[{timestamp_iso}] {status} ({', '.join(header_bits)})",
        f"Query: {query}",
    ]
    if error:
        lines.append("Error:")
        for err_line in str(error).splitlines():
            lines.append(f"  {err_line}")
    elif response_text:
        lines.append("Response:")
        for resp_line in str(response_text).splitlines():
            lines.append(f"  {resp_line}")
    else:
        lines.append("Response: (none)")
    lines.append("-" * 60)
    return "\n".join(lines) + "\n"


def append_log_entry(
    log_dir: Path,
    entry: dict[str, Any],
    when: datetime | None = None,
) -> Path:
    """Append the record to both the monthly .jsonl and human-readable .log files."""
    ts = when or datetime.now().astimezone()
    timestamp_iso = ts.isoformat(timespec="milliseconds")
    log_dir.mkdir(parents=True, exist_ok=True)

    jsonl_path = monthly_log_path(log_dir, ts)
    record = {"timestamp": timestamp_iso, **entry}
    with jsonl_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    text_path = monthly_text_log_path(log_dir, ts)
    with text_path.open("a", encoding="utf-8") as handle:
        handle.write(format_text_log_entry(timestamp_iso, entry))

    return jsonl_path
