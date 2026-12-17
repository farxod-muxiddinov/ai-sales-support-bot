"""SQLite storage for users, leads and usage stats.

sqlite3 is synchronous, so every public method runs in a worker thread
(asyncio.to_thread) to keep the bot's event loop responsive.
"""

from __future__ import annotations

import asyncio
import csv
import io
import sqlite3
from dataclasses import dataclass

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _safe_cell(value: object) -> object:
    """Stop Excel from running customer text as a formula (CSV injection)."""
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES) and not value[1:].isdigit():
        # A validated phone number like +998901234567 is kept as is.
        return "'" + value
    return value
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY,
    username    TEXT,
    full_name   TEXT,
    lang        TEXT,
    created_at  TEXT NOT NULL,
    last_seen   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS leads (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    name        TEXT NOT NULL,
    phone       TEXT NOT NULL,
    request     TEXT NOT NULL,
    lang        TEXT,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS questions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    question    TEXT NOT NULL,
    answered    INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class Stats:
    users: int
    users_today: int
    questions: int
    leads: int
    leads_today: int


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    # ---- users -------------------------------------------------------------

    def _upsert_user(self, user_id: int, username: str | None, full_name: str) -> None:
        now = _now()
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO users (user_id, username, full_name, created_at, last_seen)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET
                       username = excluded.username,
                       full_name = excluded.full_name,
                       last_seen = excluded.last_seen""",
                (user_id, username, full_name, now, now),
            )

    async def upsert_user(self, user_id: int, username: str | None, full_name: str) -> None:
        await asyncio.to_thread(self._upsert_user, user_id, username, full_name)

    def _set_lang(self, user_id: int, lang: str) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE users SET lang = ? WHERE user_id = ?", (lang, user_id))

    async def set_lang(self, user_id: int, lang: str) -> None:
        await asyncio.to_thread(self._set_lang, user_id, lang)

    def _get_lang(self, user_id: int) -> str | None:
        with self._connect() as conn:
            row = conn.execute("SELECT lang FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return row["lang"] if row else None

    async def get_lang(self, user_id: int) -> str | None:
        return await asyncio.to_thread(self._get_lang, user_id)

    # ---- leads -------------------------------------------------------------

    def _add_lead(self, user_id: int, name: str, phone: str, request: str, lang: str | None) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO leads (user_id, name, phone, request, lang, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, name, phone, request, lang, _now()),
            )
            assert cur.lastrowid is not None  # always set after a successful INSERT
            return cur.lastrowid

    async def add_lead(self, user_id: int, name: str, phone: str, request: str, lang: str | None) -> int:
        return await asyncio.to_thread(self._add_lead, user_id, name, phone, request, lang)

    def _leads_csv(self) -> bytes:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, created_at, name, phone, request, lang, user_id FROM leads ORDER BY id"
            ).fetchall()
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["id", "created_at_utc", "name", "phone", "request", "lang", "telegram_user_id"])
        writer.writerows([tuple(_safe_cell(v) for v in r) for r in rows])
        # utf-8-sig adds a BOM so Excel opens Cyrillic/Uzbek text correctly.
        return buf.getvalue().encode("utf-8-sig")

    async def leads_csv(self) -> bytes:
        return await asyncio.to_thread(self._leads_csv)

    # ---- questions & stats -------------------------------------------------

    def _log_question(self, user_id: int, question: str, answered: bool) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO questions (user_id, question, answered, created_at) VALUES (?, ?, ?, ?)",
                (user_id, question, int(answered), _now()),
            )

    async def log_question(self, user_id: int, question: str, answered: bool) -> None:
        await asyncio.to_thread(self._log_question, user_id, question, answered)

    def _stats(self) -> Stats:
        today = datetime.now(timezone.utc).date().isoformat()
        with self._connect() as conn:
            one = lambda sql, *a: conn.execute(sql, a).fetchone()[0]  # noqa: E731
            return Stats(
                users=one("SELECT COUNT(*) FROM users"),
                users_today=one("SELECT COUNT(*) FROM users WHERE created_at >= ?", today),
                questions=one("SELECT COUNT(*) FROM questions"),
                leads=one("SELECT COUNT(*) FROM leads"),
                leads_today=one("SELECT COUNT(*) FROM leads WHERE created_at >= ?", today),
            )

    async def stats(self) -> Stats:
        return await asyncio.to_thread(self._stats)
