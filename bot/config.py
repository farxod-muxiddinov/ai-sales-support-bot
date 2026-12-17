"""Application settings, read once from environment variables (.env)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def _parse_ids(raw: str) -> frozenset[int]:
    """Turn "123, 456" into {123, 456}; ignore empty or invalid parts."""
    ids: set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            ids.add(int(part))
    return frozenset(ids)


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_ids: frozenset[int] = field(default_factory=frozenset)
    claude_model: str = "claude-opus-5-5"
    claude_effort: str = "low"
    db_path: Path = BASE_DIR / "data" / "bot.db"
    knowledge_dir: Path = BASE_DIR / "knowledge"
    history_turns: int = 6
    rate_limit_seconds: float = 1.5


def load_settings() -> Settings:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN is not set. Copy .env.example to .env and fill it in.")
    return Settings(
        bot_token=token,
        admin_ids=_parse_ids(os.getenv("ADMIN_IDS", "")),
        claude_model=os.getenv("CLAUDE_MODEL", "claude-opus-5-5").strip(),
        claude_effort=os.getenv("CLAUDE_EFFORT", "low").strip(),
        db_path=Path(os.getenv("DB_PATH", str(BASE_DIR / "data" / "bot.db"))),
        knowledge_dir=Path(os.getenv("KNOWLEDGE_DIR", str(BASE_DIR / "knowledge"))),
    )
