"""OAuth helper utilities for obtaining YouTube Data API access tokens."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from .config import OAUTH_CLIENT_FILE, OAUTH_TOKEN_FILE

SCOPES = ["https://www.googleapis.com/auth/youtube.readonly"]


def _load_credentials(token_path: Path) -> Optional[Credentials]:
    if not token_path.exists():
        return None

    data = json.loads(token_path.read_text(encoding="utf-8"))
    creds = Credentials.from_authorized_user_info(data, SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_path.write_text(creds.to_json(), encoding="utf-8")
    return creds


def _run_oauth_flow(client_path: Path) -> Credentials:
    flow = InstalledAppFlow.from_client_secrets_file(str(client_path), SCOPES)
    creds = flow.run_local_server(port=0)
    OAUTH_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return creds


def get_oauth_credentials() -> Optional[Credentials]:
    """Return valid OAuth credentials if configuration is present."""

    if not OAUTH_CLIENT_FILE.exists():
        return None

    creds = _load_credentials(OAUTH_TOKEN_FILE)
    if creds and creds.valid:
        return creds
    if creds and creds.refresh_token:
        try:
            creds.refresh(Request())
            OAUTH_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
            return creds
        except Exception:
            pass

    try:
        return _run_oauth_flow(OAUTH_CLIENT_FILE)
    except Exception as exc:  # noqa: BLE001
        print(f"OAuth flow failed: {exc}")
        return None
