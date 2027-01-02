# `google_home_cli` Agent Guidelines

- Keep both monthly logs working in `C:\logs\google_home_cli\`:
  - `google_home_cli_YYYY-MM.jsonl` (structured JSON Lines)
  - `google_home_cli_YYYY-MM.log` (human-readable text)
- Documentation sync target: `README.md` syncs to `C:\BAT\docs\google-home-cli.md` via `C:\BAT\sync-bat-documentation.bat`.
- Whenever `README.md` is updated, keep it free of local `C:\BAT` / `C:\UTIL2` paths, sync it to `C:\BAT\docs\google-home-cli.md`, and disclose any `C:\BAT` changes.
- Never commit or copy `.venv\`, `__pycache__\`, `*.bak`, `credentials.json`, `*client_secret*.json`, or log files into any git repo.
- Run offline unit tests after code changes: `.venv\Scripts\python.exe -m unittest discover -s tests -v`.
