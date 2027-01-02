"""CLI argument parsing and orchestration for google-home.py."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
import time
import traceback
from typing import Sequence

from google_home_cli.assistant import (
    AssistantError,
    default_device_id,
    default_device_model_id,
    default_lang,
    send_command,
)
from google_home_cli.auth import (
    AuthError,
    default_creds_path,
    load_credentials,
    run_auth_flow,
)
from google_home_cli.logging_utils import append_log_entry, default_log_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="google-home.py",
        description=(
            "Send semantic smart-home commands to Google Home / Assistant "
            "from the command line and log every command/response monthly."
        ),
    )
    parser.add_argument(
        "--auth",
        metavar="CLIENT_SECRET_JSON",
        help="Run one-time OAuth setup using Google Cloud client_secret.json.",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="With --auth, print the authorization URL instead of opening a browser.",
    )
    parser.add_argument(
        "--creds",
        type=Path,
        default=default_creds_path(),
        help="Path to cached OAuth credentials JSON (env: GOOGLE_HOME_CREDS).",
    )
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=default_log_dir(),
        help="Directory for monthly JSONL log files (env: GOOGLE_HOME_LOG_DIR).",
    )
    parser.add_argument(
        "--lang",
        default=default_lang(),
        help="Assistant language code, e.g. en-US (env: GOOGLE_HOME_LANG).",
    )
    parser.add_argument(
        "--device-model-id",
        default=default_device_model_id(),
        help="Optional registered device model ID (env: GOOGLE_HOME_DEVICE_MODEL_ID).",
    )
    parser.add_argument(
        "--device-id",
        default=default_device_id(),
        help="Optional registered device instance ID (env: GOOGLE_HOME_DEVICE_ID).",
    )
    parser.add_argument(
        "--log-html",
        action="store_true",
        help="Include full raw response HTML in the monthly JSONL log file.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate arguments and paths without contacting Google or writing logs.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print extra diagnostic details to stderr.",
    )
    parser.add_argument(
        "query",
        nargs="*",
        help='Command to send, e.g. turn on the bedroom lights (quotes optional).',
    )
    return parser


def _safe_log(log_dir: Path, entry: dict, verbose: bool = False) -> None:
    try:
        log_path = append_log_entry(log_dir, entry)
        if verbose:
            print(f"[log] {log_path}", file=sys.stderr)
    except OSError as exc:
        print(f"Warning: failed to write log in {log_dir}: {exc}", file=sys.stderr)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.auth:
        if args.dry_run:
            print(f"[dry-run] Would authenticate using {args.auth} -> {args.creds}")
            return 0
        try:
            saved = run_auth_flow(
                Path(args.auth).expanduser(),
                args.creds.expanduser(),
                open_browser=not args.no_browser,
            )
        except AuthError as exc:
            print(f"Auth error: {exc}", file=sys.stderr)
            return 2
        except Exception as exc:
            print(f"Auth error: {exc}", file=sys.stderr)
            if args.verbose:
                traceback.print_exc(file=sys.stderr)
            return 2
        print(f"Authentication complete. Credentials saved to: {saved}")
        return 0

    query = " ".join(args.query).strip()
    if not query:
        parser.print_usage(sys.stderr)
        print("Error: provide a command, e.g.: google-home.bat turn on the bedroom lights", file=sys.stderr)
        return 2

    if args.dry_run:
        print(f"[dry-run] query={query!r}")
        print(f"[dry-run] lang={args.lang} creds={args.creds} log_dir={args.log_dir}")
        print(f"[dry-run] device_model_id={args.device_model_id} device_id={args.device_id}")
        return 0

    start = time.perf_counter()
    try:
        creds = load_credentials(args.creds.expanduser())
        result = send_command(
            creds,
            query,
            language_code=args.lang,
            device_model_id=args.device_model_id,
            device_id=args.device_id,
            display=True,
            audio_out=False,
        )
    except AuthError as exc:
        duration_ms = round((time.perf_counter() - start) * 1000)
        _safe_log(
            args.log_dir.expanduser(),
            {
                "query": query,
                "status": "auth_error",
                "exit_code": 2,
                "duration_ms": duration_ms,
                "response_text": None,
                "response_html": None,
                "audio_bytes": 0,
                "error": str(exc),
                "lang": args.lang,
            },
            verbose=args.verbose,
        )
        print(f"Auth error: {exc}", file=sys.stderr)
        return 2
    except AssistantError as exc:
        duration_ms = round((time.perf_counter() - start) * 1000)
        _safe_log(
            args.log_dir.expanduser(),
            {
                "query": query,
                "status": "error",
                "exit_code": 1,
                "duration_ms": duration_ms,
                "response_text": None,
                "response_html": None,
                "audio_bytes": 0,
                "error": str(exc),
                "lang": args.lang,
            },
            verbose=args.verbose,
        )
        print(f"Error: {exc}", file=sys.stderr)
        if args.verbose:
            traceback.print_exc(file=sys.stderr)
        return 1

    duration_ms = round((time.perf_counter() - start) * 1000)
    log_entry = {
        "query": query,
        "status": "ok",
        "exit_code": 0,
        "duration_ms": duration_ms,
        "response_text": result.text,
        "response_html_bytes": len(result.html.encode("utf-8")) if result.html else 0,
        "audio_bytes": result.audio_bytes,
        "error": None,
        "lang": args.lang,
    }
    if args.log_html:
        log_entry["response_html"] = result.html
    _safe_log(args.log_dir.expanduser(), log_entry, verbose=args.verbose)

    if result.text:
        print(result.text)
    else:
        print("[ok - no text response returned]")
    if args.verbose and result.html:
        print(f"[verbose] response_html length={len(result.html)}", file=sys.stderr)
    return 0
