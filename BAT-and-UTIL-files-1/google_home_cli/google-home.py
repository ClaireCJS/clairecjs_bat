"""Command-line entry point for C:\\util2\\google_home_cli\\google-home.py."""

from __future__ import annotations

import sys

from google_home_cli.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
