# Google Home CLI

Lightweight, modular Python CLI bridge for sending semantic smart-home commands to Google Home / Assistant from the Windows command line, with monthly logging (both JSONL and human-readable `.log`) to `C:\logs\google_home_cli\`.

## Quick Usage

```bat
google-home.bat turn on the bedroom lights
google-home.bat "set bedroom lights to 30%"
google-home.bat what time is it
```

First-time setup (creating `client_secret.json` and running `--auth`): see [SETUP.md](SETUP.md).

## Layout (Ready for Future Modules)

- `google-home.py` — Thin command-line entry point
- `google-home.bat` — Windows launcher using the isolated `.venv`
- `google_home_cli/cli.py` — Argument parsing, output, and error/exit-code handling
- `google_home_cli/auth.py` — OAuth 2.0 setup, credential storage, and silent token refresh
- `google_home_cli/assistant.py` — `gassist-text` gRPC wrapper (`send_command`)
- `google_home_cli/logging_utils.py` — Monthly UTF-8 logger writing both `google_home_cli_YYYY-MM.jsonl` and human-readable `google_home_cli_YYYY-MM.log` under `C:\logs\google_home_cli\`
- `tests/test_cli.py` — Unit tests (run offline with mocks)
- `requirements.txt` — Python dependencies installed in `.venv`

## Running Tests

```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
```
