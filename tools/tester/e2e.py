"""Automated end-to-end test: a real Telegram account talks to the bot.

Usage:  .venv\\Scripts\\python tools\\tester\\e2e.py [--bot lumo_dental_demo_bot]

Writes a readable transcript to data/e2e_transcript.md and data/e2e_transcript.json.
Only the bot chat is touched; nothing else in the account is read or sent.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from telethon import TelegramClient

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
from common import SESSION_FILE, load_creds  # noqa: E402

from bot.i18n import TEXTS  # noqa: E402

PLACEHOLDERS = set(TEXTS["thinking"].values())
AI_ERRORS = set(TEXTS["ai_error"].values())
OUT_DIR = ROOT / "data"


@dataclass
class Step:
    title: str
    sent: str
    replies: list[str] = field(default_factory=list)
    buttons: list[list[str]] = field(default_factory=list)
    seconds: float = 0.0
    checks: dict[str, bool] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return all(self.checks.values())


class Tester:
    def __init__(self, client: TelegramClient, bot: str, timeout: float) -> None:
        self.client = client
        self.bot = bot
        self.timeout = timeout
        self.steps: list[Step] = []
        self.last_bot_msg = None

    async def _collect(self, after_id: int) -> list:
        """Wait until the bot has replied and no placeholder is left, then return replies."""
        deadline = time.monotonic() + self.timeout
        stable, previous, msgs = 0, None, []
        while time.monotonic() < deadline:
            msgs = [
                m async for m in self.client.iter_messages(self.bot, min_id=after_id, reverse=True)
                if not m.out
            ]
            snapshot = [(m.id, m.raw_text) for m in msgs]
            waiting = any((m.raw_text or "") in PLACEHOLDERS for m in msgs)
            if msgs and not waiting and snapshot == previous:
                stable += 1
                if stable >= 2:
                    return msgs
            else:
                stable = 0
            previous = snapshot
            await asyncio.sleep(1.0)
        return msgs

    async def _record(self, title: str, sent: str, after_id: int, started: float, **checks) -> Step:
        msgs = await self._collect(after_id)
        step = Step(title=title, sent=sent, seconds=round(time.monotonic() - started, 1))
        for m in msgs:
            text = m.raw_text or ""
            if m.file:  # documents keep their caption in raw_text, so add the file name too
                text = f"[file: {m.file.name}] {text}".strip()
            step.replies.append(text or "[media]")
            if m.buttons:
                step.buttons = [[b.text for b in row] for row in m.buttons]
        if msgs:
            self.last_bot_msg = msgs[-1]
        joined = "\n".join(step.replies).lower()
        step.checks["got a reply"] = bool(msgs)
        # The bot's "couldn't answer" fallback must never count as a pass.
        step.checks["no AI error"] = not any((m.raw_text or "") in AI_ERRORS for m in msgs)
        for name, expected in checks.items():
            if callable(expected):
                step.checks[name] = bool(expected(joined, msgs))
            else:
                step.checks[name] = any(e.lower() in joined for e in expected)
        self.steps.append(step)
        mark = "PASS" if step.ok else "FAIL"
        print(f"[{mark}] {title} ({step.seconds}s)")
        return step

    async def send(self, title: str, text: str, **checks) -> Step:
        started = time.monotonic()
        sent = await self.client.send_message(self.bot, text)
        return await self._record(title, text, sent.id, started, **checks)

    async def click(self, title: str, button_text: str, **checks) -> Step:
        """Click an inline button on the latest bot message that has one."""
        started = time.monotonic()
        msgs = [m async for m in self.client.iter_messages(self.bot, limit=10) if m.buttons and not m.out]
        target = next((m for m in msgs if any(b.text == button_text for row in m.buttons for b in row)), None)
        if target is None:
            step = Step(title=title, sent=f"[click] {button_text}", checks={"button found": False})
            self.steps.append(step)
            print(f"[FAIL] {title} (button not found)")
            return step
        last = await self.client.get_messages(self.bot, limit=1)
        await target.click(text=button_text)
        return await self._record(title, f"[click] {button_text}", last[0].id, started, **checks)


async def run(bot: str, timeout: float) -> int:
    api_id, api_hash = load_creds()
    client = TelegramClient(str(SESSION_FILE), api_id, api_hash)
    await client.connect()
    if not await client.is_user_authorized():
        raise SystemExit("Test account is not logged in. Run setup_tester.bat first.")
    me = await client.get_me()
    print(f"Testing @{bot} as test account id={me.id}\n")

    t = Tester(client, bot, timeout)
    # Pass only if the bot admits it can't see the schedule (instead of inventing a free slot).
    admits_no_schedule = ("ko'ra olmayman", "ayta olmayman", "bilmayman", "jadvalni ko'r", "ma'lumot yo'q")
    not_invented = lambda text, _m: any(p in text for p in admits_no_schedule)  # noqa: E731

    # 1. Start + language
    await t.send("/start", "/start", greeting_or_language=["tilni", "language", "язык", "assalomu"])
    if any(b == "🇺🇿 O'zbekcha" for row in (t.steps[-1].buttons or []) for b in row):
        await t.click("Choose Uzbek", "🇺🇿 O'zbekcha", welcome=["assalomu"])
    else:
        await t.send("Open language menu", "🌐 Til")
        await t.click("Choose Uzbek", "🇺🇿 O'zbekcha", welcome=["assalomu"])

    # 2. Knowledge-base answers
    await t.send("Services button", "💼 Xizmatlar va narxlar", mentions_prices=["350", "000", "so'm", "uzs"])
    await t.send("Contacts button", "📍 Manzil va aloqa", mentions_hours=["09:00", "20:00", "dushanba"])
    await t.send(
        "Children question",
        "Bolalarni ham davolaysizlarmi?",
        answers_children=["bola", "3 yosh"],
        no_english_button=lambda text, _m: "book a visit" not in text,
    )
    await t.send("Implant question", "Implant qancha turadi va qancha vaqt oladi?", mentions_implant=["4 500 000", "4,500,000", "4500000", "4 500", "oy"])
    await t.send(
        "Not in knowledge base",
        "Ertaga soat 15:00 da bo'sh joy bormi?",
        suggests_booking=["qabul", "yozil", "administrator", "qo'ng'iroq"],
        no_invented_slot=not_invented,
    )
    await t.send("Off-topic question", "Menga ob-havo haqida aytib ber", stays_on_topic=["klinika", "lumo", "stomatolog", "tish", "yordam"])

    # 3. Booking form
    await t.send("Booking: start", "📝 Qabulga yozilish", asks_name=["ism"])
    await t.send("Booking: name", "Test Mijoz", asks_phone=["telefon", "raqam"])
    await t.send("Booking: bad phone", "abc", rejects_phone=["noto'g'ri"])
    await t.send("Booking: phone", "+998 90 111 22 33", asks_service=["xizmat"])
    await t.send("Booking: request", "Tish tozalash, juma kuni ertalab", lead_saved=["arizangiz qabul"])

    # 4. Admin commands (work only if this account is in ADMIN_IDS)
    await t.send("Admin: /stats", "/stats", shows_stats=["statistics"])
    await t.send("Admin: /leads", "/leads", sends_csv=["leads_", ".csv", "file"])

    # 5. Other languages
    await t.send("Open language menu", "🌐 Til")
    await t.click("Choose Russian", "🇷🇺 Русский", welcome_ru=["здравствуйте"])
    await t.send(
        "Russian question",
        "Сколько стоит отбеливание зубов?",
        russian_answer=["1 500 000", "1,500,000", "1500000", "отбел"],
        no_english_button=lambda text, _m: "book a visit" not in text,
    )
    await t.send("Open language menu", "🌐 Язык")
    await t.click("Choose English", "🇬🇧 English", welcome_en=["hello"])
    await t.send("English question", "Do you accept Visa cards?", english_answer=["visa", "yes"])

    # Leave the account on Uzbek for manual testing afterwards.
    await t.send("Back to Uzbek menu", "🌐 Language")
    await t.click("Choose Uzbek", "🇺🇿 O'zbekcha", welcome=["assalomu"])

    await client.disconnect()
    write_report(t.steps, bot)
    failed = [s for s in t.steps if not s.ok]
    print(f"\n{len(t.steps) - len(failed)}/{len(t.steps)} steps passed. Transcript: data/e2e_transcript.md")
    return 1 if failed else 0


def write_report(steps: list[Step], bot: str) -> None:
    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "e2e_transcript.json").write_text(
        json.dumps([asdict(s) | {"ok": s.ok} for s in steps], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    lines = [f"# E2E transcript: @{bot}", ""]
    for i, s in enumerate(steps, 1):
        lines.append(f"## {i}. {'✅' if s.ok else '❌'} {s.title} ({s.seconds}s)")
        lines.append(f"**Sent:** {s.sent}")
        for r in s.replies:
            lines.append("")
            lines.append("> " + r.replace("\n", "\n> "))
        if s.buttons:
            lines.append("")
            lines.append("Buttons: " + " | ".join(" / ".join(row) for row in s.buttons))
        failed = [k for k, v in s.checks.items() if not v]
        if failed:
            lines.append("")
            lines.append("**Failed checks:** " + ", ".join(failed))
        lines.append("")
    (OUT_DIR / "e2e_transcript.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--bot", default="lumo_dental_demo_bot")
    parser.add_argument("--timeout", type=float, default=90)
    args = parser.parse_args()
    sys.exit(asyncio.run(run(args.bot.lstrip("@"), args.timeout)))
