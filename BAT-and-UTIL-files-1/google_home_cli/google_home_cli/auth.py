"""OAuth 2.0 credential loading, interactive setup, and token refresh."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

SCOPES = ["https://www.googleapis.com/auth/assistant-sdk-prototype"]


class AuthError(RuntimeError):
    """Raised when credentials are missing, invalid, or cannot be refreshed."""


def default_creds_path() -> Path:
    """Return the default cached OAuth credentials path."""
    env_path = os.environ.get("GOOGLE_HOME_CREDS")
    if env_path:
        return Path(env_path).expanduser()
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else Path.home() / ".config"
    return base / "google_home_cli" / "credentials.json"


def _save_credentials(creds: Any, creds_path: Path) -> None:
    creds_path.parent.mkdir(parents=True, exist_ok=True)
    creds_path.write_text(creds.to_json(), encoding="utf-8")


def run_auth_flow(
    client_secret_path: Path,
    creds_path: Path,
    open_browser: bool = True,
) -> Path:
    """Run Google's Desktop OAuth loopback flow and persist credentials."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    if not client_secret_path.exists():
        raise AuthError(
            f"Client secret file not found: {client_secret_path}\n"
            r"See C:\util2\google_home_cli\SETUP.md to create client_secret.json."
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_path), SCOPES)
    creds = flow.run_local_server(port=0, open_browser=open_browser)
    _save_credentials(creds, creds_path)
    return creds_path


def load_credentials(creds_path: Path) -> Any:
    """Load cached OAuth credentials, refreshing silently if expired."""
    import google.oauth2.credentials
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request

    if not creds_path.exists():
        raise AuthError(
            f"Credentials not found at {creds_path}.\n"
            f'Run: C:\\util2\\google_home_cli\\google-home.bat --auth "<path-to-client_secret.json>"\n'
            r"See C:\util2\google_home_cli\SETUP.md if you do not have client_secret.json yet."
        )

    try:
        data = json.loads(creds_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AuthError(f"Failed to read credentials file {creds_path}: {exc}") from exc

    creds = google.oauth2.credentials.Credentials.from_authorized_user_info(data, SCOPES)
    if not creds.valid:
        if not creds.refresh_token:
            raise AuthError(
                f"Credentials in {creds_path} are expired and have no refresh token.\n"
                "Re-run --auth with your client_secret.json file."
            )
        try:
            creds.refresh(Request())
        except RefreshError as exc:
            raise AuthError(
                f"Failed to refresh Google OAuth token: {exc}\n"
                "If your Google Cloud OAuth app is still in 'Testing' status, tokens expire every 7 days.\n"
                "Switch Publishing status to 'In production' in Google Auth Platform -> Audience, then re-run --auth."
            ) from exc
        _save_credentials(creds, creds_path)

    return creds
