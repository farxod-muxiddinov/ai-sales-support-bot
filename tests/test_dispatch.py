"""End-to-end handler tests: real aiogram Dispatcher, fake Telegram session."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from types import SimpleNamespace

from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.methods import EditMessageText, SendDocument, SendMessage
from aiogram.types import Chat, Message, Update, User

from bot.ai import Assistant
from bot.config import Settings
from bot.db import Database
from bot.handlers import build_router
from bot.throttle import Throttle

ADMIN, CUSTOMER = 1001, 2002


class FakeSession(BaseSession):
    """Records every Bot API call instead of sending it."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list = []

    async def make_request(self, bot, method, timeout=None):  # type: ignore[override]
        self.calls.append(method)
        if isinstance(method, (SendMessage, SendDocument, EditMessageText)):
            return Message(
                message_id=len(self.calls),
                date=dt.datetime.now(),
                chat=Chat(id=getattr(method, "chat_id", 0) or 0, type="private"),
                text=getattr(method, "text", None),
            ).as_(bot)  # like the real session: returned objects are bound to the bot
        return True

    async def stream_content(self, *args, **kwargs):  # pragma: no cover
        yield b""

    async def close(self) -> None:
        pass


class FakeAssistant(Assistant):
    def __init__(self) -> None:  # skip the real client
        self.company = "Test Clinic"
        self.questions: list[str] = []

    def reset(self, user_id: int) -> None:
        pass

    async def answer(self, user_id, question, lang):  # type: ignore[override]
        self.questions.append(question)
        return f"AI: {question}"


# One dispatcher for the whole module: the router tree can be attached only once.
DP = Dispatcher()
DP.include_router(build_router())


def _setup(tmp_path: Path):
    session = FakeSession()
    bot = Bot("42:TEST", session=session)
    settings = Settings(bot_token="42:TEST", admin_ids=frozenset({ADMIN}), db_path=tmp_path / "t.db")
    db = Database(settings.db_path)
    assistant = FakeAssistant()
    dp = DP
    dp.workflow_data.update(settings=settings, db=db, assistant=assistant, throttle=Throttle(0))
    counter = SimpleNamespace(n=0)

    async def send(user_id: int, text: str | None = None, **extra):
        counter.n += 1
        msg = Message(
            message_id=counter.n,
            date=dt.datetime.now(),
            chat=Chat(id=user_id, type="private"),
            from_user=User(id=user_id, is_bot=False, first_name="Ali"),
            text=text,
            **extra,
        )
        session.calls.clear()
        await dp.feed_update(bot, Update(update_id=counter.n, message=msg))
        return [c for c in session.calls if isinstance(c, (SendMessage, EditMessageText, SendDocument))]

    return send, db, assistant


def _texts(calls) -> list[str]:
    return [c.text for c in calls if getattr(c, "text", None)]


async def test_start_asks_language_then_ai_answers(tmp_path: Path) -> None:
    send, db, assistant = _setup(tmp_path)
    calls = await send(CUSTOMER, "/start")
    assert "Choose your language" in _texts(calls)[0]

    await db.set_lang(CUSTOMER, "en")
    calls = await send(CUSTOMER, "Do you treat children?")
    # A placeholder is sent, then edited into the AI answer.
    assert isinstance(calls[-1], EditMessageText)
    assert calls[-1].text == "AI: Do you treat children?"
    assert (await db.stats()).questions == 1


async def test_booking_flow_creates_lead_and_notifies_admin(tmp_path: Path) -> None:
    send, db, _ = _setup(tmp_path)
    await send(CUSTOMER, "/start")
    await db.set_lang(CUSTOMER, "uz")

    await send(CUSTOMER, "📝 Qabulga yozilish")
    await send(CUSTOMER, "Ali")
    bad = await send(CUSTOMER, "abc")
    assert "noto'g'ri" in _texts(bad)[0]
    await send(CUSTOMER, "90 123 45 67")
    calls = await send(CUSTOMER, "Tish tozalash, juma kuni")

    assert (await db.stats()).leads == 1
    admin_msgs = [c for c in calls if isinstance(c, SendMessage) and c.chat_id == ADMIN]
    assert admin_msgs and "+998901234567" in admin_msgs[0].text
    assert any("№1" in t for t in _texts(calls))


async def test_admin_commands_are_admin_only(tmp_path: Path) -> None:
    send, _, assistant = _setup(tmp_path)
    await send(CUSTOMER, "/start")  # also clears any form state from earlier tests
    assert await send(CUSTOMER, "/stats") == []  # silently ignored for customers
    assert assistant.questions == []  # and never sent to the AI

    calls = await send(ADMIN, "/stats")
    assert "Statistics" in _texts(calls)[0]
    calls = await send(ADMIN, "/leads")
    assert isinstance(calls[0], SendDocument)
