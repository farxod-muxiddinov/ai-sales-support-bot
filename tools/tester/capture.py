"""Record short real English and Russian conversations for portfolio images.

Usage: .venv\\Scripts\\python tools\\tester\\capture.py
Writes data/capture.json (one list of steps per scenario).
"""

from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import asdict
from pathlib import Path

from telethon import TelegramClient

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import SESSION_FILE, load_creds  # noqa: E402
from e2e import OUT_DIR, Tester  # noqa: E402


async def choose(t: Tester, menu_text: str, button: str) -> None:
    await t.send("menu", menu_text)
    await t.click("choose", button)


async def main(bot: str = "lumo_dental_demo_bot") -> None:
    api_id, api_hash = load_creds()
    client = TelegramClient(str(SESSION_FILE), api_id, api_hash)
    await client.connect()
    t = Tester(client, bot, timeout=90)
    scenarios: dict[str, list] = {}

    await t.send("start", "/start")
    await choose(t, "/language", "🇬🇧 English")
    start = len(t.steps)
    await t.send("q", "Hi! How much does teeth whitening cost, and is it painful?")
    await t.send("q", "Can I come tomorrow at 3 pm?")
    await t.send("book", "📝 Book a visit")
    await t.send("name", "Michael")
    await t.send("phone", "+998 90 555 12 34")
    await t.send("request", "Teeth whitening, tomorrow after 3 pm")
    scenarios["en"] = t.steps[start:]

    await choose(t, "🌐 Language", "🇷🇺 Русский")
    start = len(t.steps)
    await t.send("q", "Здравствуйте! Вы лечите детей? Сколько стоит детская пломба?")
    await t.send("q", "А какие у вас способы оплаты?")
    await t.send("q", "Где вы находитесь и до скольки работаете?")
    scenarios["ru"] = t.steps[start:]

    start = len(t.steps)
    await t.send("stats", "/stats")
    scenarios["admin"] = t.steps[start:]

    await choose(t, "🌐 Язык", "🇺🇿 O'zbekcha")
    await client.disconnect()

    OUT_DIR.mkdir(exist_ok=True)
    data = {k: [asdict(s) | {"ok": s.ok} for s in v] for k, v in scenarios.items()}
    (OUT_DIR / "capture.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved data/capture.json")


if __name__ == "__main__":
    asyncio.run(main())
