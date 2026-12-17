"""Shared paths and credential loading for the Telegram test account."""

from __future__ import annotations

import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
CREDS_FILE = HERE / "tester.env"      # TG_API_ID / TG_API_HASH, never committed
SESSION_FILE = HERE / "tester"        # Telethon adds ".session"


def save_creds(api_id: int, api_hash: str) -> None:
    CREDS_FILE.write_text(f"TG_API_ID={api_id}\nTG_API_HASH={api_hash}\n", encoding="utf-8")


def load_creds() -> tuple[int, str]:
    if not CREDS_FILE.exists():
        raise SystemExit("No test account yet. Run setup_tester.bat first.")
    values: dict[str, str] = {}
    for line in CREDS_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    api_id = values.get("TG_API_ID") or os.getenv("TG_API_ID", "")
    api_hash = values.get("TG_API_HASH") or os.getenv("TG_API_HASH", "")
    if not api_id.isdigit() or not api_hash:
        raise SystemExit("tester.env is incomplete. Run setup_tester.bat again.")
    return int(api_id), api_hash
