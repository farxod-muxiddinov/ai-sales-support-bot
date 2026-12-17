"""Offline tests: no Telegram or Claude network calls are made."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from types import SimpleNamespace

import pytest

from bot.ai import Assistant, company_name, load_knowledge
from bot.config import _parse_ids
from bot.db import Database
from bot.i18n import LANGUAGES, TEXTS, t
from bot.throttle import Throttle
from bot.validators import clean_text, normalize_phone

ROOT = Path(__file__).resolve().parent.parent


# ---- validators -------------------------------------------------------------

@pytest.mark.parametrize(
    "raw, expected",
    [
        ("+998 90 123-45-67", "+998901234567"),
        ("901234567", "+998901234567"),
        ("(90) 123 45 67", "+998901234567"),
        ("+1 415 555 0100", "+14155550100"),
        ("hello", None),
        ("123", None),
        ("", None),
    ],
)
def test_normalize_phone(raw: str, expected: str | None) -> None:
    assert normalize_phone(raw) == expected


def test_clean_text_trims_and_limits() -> None:
    assert clean_text("  a \n  b  ") == "a b"
    assert len(clean_text("x" * 900, limit=50)) == 50
    assert clean_text(None) == ""


def test_parse_admin_ids() -> None:
    assert _parse_ids("1, 22 ,bad,, -100") == {1, 22, -100}


# ---- i18n -------------------------------------------------------------------

def test_every_text_has_every_language() -> None:
    for key, variants in TEXTS.items():
        assert set(variants) == set(LANGUAGES), key


def test_t_falls_back_to_english() -> None:
    assert t("cancelled", "de") == TEXTS["cancelled"]["en"]
    assert "#7" in t("lead_done", "en", name="Ali", lead_id=7)


# ---- throttle ---------------------------------------------------------------

def test_throttle() -> None:
    th = Throttle(2.0)
    assert th.allow(1, now=0.0)
    assert not th.allow(1, now=1.0)
    assert th.allow(2, now=1.0)  # other users are independent
    assert th.allow(1, now=2.5)


# ---- database ---------------------------------------------------------------

async def test_database_flow(tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db")
    await db.upsert_user(10, "ali", "Ali Valiyev")
    assert await db.get_lang(10) is None
    await db.set_lang(10, "uz")
    assert await db.get_lang(10) == "uz"

    lead_id = await db.add_lead(10, "Ali", "+998901234567", "Cleaning, Friday", "uz")
    assert lead_id == 1
    await db.log_question(10, "Narxlar?", answered=True)

    s = await db.stats()
    assert (s.users, s.leads, s.questions, s.leads_today) == (1, 1, 1, 1)

    rows = list(csv.reader(io.StringIO((await db.leads_csv()).decode("utf-8-sig"))))
    assert rows[0][0] == "id"
    assert rows[1][2:5] == ["Ali", "+998901234567", "Cleaning, Friday"]

    # Customer text that looks like a formula must not run when the admin opens the CSV in Excel.
    await db.add_lead(1, "=HYPERLINK(\"x\")", "+998901234567", "@SUM(A1)", "en")
    rows = list(csv.reader(io.StringIO((await db.leads_csv()).decode("utf-8-sig"))))
    assert rows[2][2] == "'=HYPERLINK(\"x\")" and rows[2][4] == "'@SUM(A1)"


# ---- knowledge & assistant --------------------------------------------------

def test_sample_knowledge_loads() -> None:
    kb = load_knowledge(ROOT / "knowledge")
    assert company_name(kb) == "Lumo Dental"
    assert "Professional cleaning" in kb


class FakeMessages:
    def __init__(self, replies: list[SimpleNamespace]) -> None:
        self.replies = replies
        self.calls: list[dict] = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.replies.pop(0)


def _reply(text: str, stop_reason: str = "end_turn") -> SimpleNamespace:
    return SimpleNamespace(
        stop_reason=stop_reason,
        stop_details=None,
        content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=text)],
    )


def _assistant(replies: list[SimpleNamespace], **kw) -> tuple[Assistant, FakeMessages]:
    fake = FakeMessages(replies)
    client = SimpleNamespace(beta=SimpleNamespace(messages=fake))
    kb = "Company: Test Clinic\nCleaning: 100"
    return Assistant(kb, model=kw.pop("model", "claude-opus-5-5"), client=client, **kw), fake  # type: ignore[arg-type]


async def test_assistant_answers_and_keeps_text_history() -> None:
    assistant, fake = _assistant([_reply("Cleaning costs 100."), _reply("You're welcome!")])
    assert assistant.company == "Test Clinic"

    assert await assistant.answer(1, "How much is cleaning?", "en") == "Cleaning costs 100."
    assert await assistant.answer(1, "Thanks", "en") == "You're welcome!"

    second = fake.calls[1]
    # Only plain text is replayed: no thinking blocks in history.
    assert [m["role"] for m in second["messages"]] == ["user", "assistant", "user"]
    assert second["messages"][1]["content"] == "Cleaning costs 100."
    assert second["fallbacks"] == "default"
    assert second["output_config"] == {"effort": "low"}
    # The system prompt is identical on every call, so the cache can hit.
    assert fake.calls[0]["system"] == second["system"]


async def test_booking_button_label_is_in_users_language() -> None:
    assistant, fake = _assistant([_reply("ok"), _reply("ok")])
    await assistant.answer(1, "Narxi?", "uz")
    await assistant.answer(2, "Цена?", "ru")
    assert TEXTS["btn_book"]["uz"] in fake.calls[0]["messages"][-1]["content"]
    assert TEXTS["btn_book"]["ru"] in fake.calls[1]["messages"][-1]["content"]
    assert "Book a visit" not in fake.calls[0]["system"][0]["text"]


async def test_history_is_trimmed_in_pairs() -> None:
    assistant, fake = _assistant([_reply(f"a{i}") for i in range(4)], history_turns=1)
    for i in range(4):
        await assistant.answer(1, f"q{i}", "uz")
    last = fake.calls[-1]["messages"]
    assert len(last) == 3 and last[0]["role"] == "user"


async def test_refusal_returns_none_and_is_not_stored() -> None:
    assistant, fake = _assistant([_reply("", stop_reason="refusal"), _reply("ok")])
    assert await assistant.answer(1, "bad", "en") is None
    await assistant.answer(1, "good", "en")
    assert len(fake.calls[1]["messages"]) == 1


async def test_no_fallbacks_for_models_without_them() -> None:
    assistant, fake = _assistant([_reply("hi")], model="claude-haiku-5-5")
    await assistant.answer(1, "hi", "en")
    assert "fallbacks" not in fake.calls[0]


def test_router_tree_builds() -> None:
    from bot.handlers import build_router

    names = [r.name for r in build_router().sub_routers]
    assert names[-1] == "chat"  # catch-all must stay last
