"""Free-form questions answered by Claude. This router must be registered last."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import Message

from bot.ai import Assistant
from bot.db import Database
from bot.i18n import all_variants, t
from bot.throttle import Throttle

router = Router(name="chat")


async def _reply_with_ai(
    message: Message, question: str, db: Database, assistant: Assistant, throttle: Throttle
) -> None:
    user = message.from_user
    if user is None:
        return
    lang = await db.get_lang(user.id)
    if not throttle.allow(user.id):
        await message.answer(t("too_fast", lang))
        return

    await db.upsert_user(user.id, user.username, user.full_name)
    placeholder = await message.answer(t("thinking", lang))
    reply = await assistant.answer(user.id, question, lang)
    await db.log_question(user.id, question, answered=reply is not None)

    # parse_mode=None: model text is sent as-is, so stray "<" or "&" can't break HTML parsing.
    await placeholder.edit_text(reply or t("ai_error", lang), parse_mode=None)


@router.message(F.text.in_(all_variants("btn_services")))
async def services(message: Message, db: Database, assistant: Assistant, throttle: Throttle) -> None:
    lang = await db.get_lang(message.from_user.id) if message.from_user else None
    await _reply_with_ai(message, t("ask_services_prompt", lang), db, assistant, throttle)


@router.message(F.text.in_(all_variants("btn_contacts")))
async def contacts(message: Message, db: Database, assistant: Assistant, throttle: Throttle) -> None:
    lang = await db.get_lang(message.from_user.id) if message.from_user else None
    await _reply_with_ai(message, t("ask_contacts_prompt", lang), db, assistant, throttle)


@router.message(F.text & ~F.text.startswith("/"))
async def free_question(message: Message, db: Database, assistant: Assistant, throttle: Throttle) -> None:
    question = (message.text or "").strip()[:1000]
    if question:
        await _reply_with_ai(message, question, db, assistant, throttle)


@router.message()
async def non_text(message: Message, db: Database) -> None:
    if message.text:  # an unknown /command: stay quiet instead of a confusing reply
        return
    lang = await db.get_lang(message.from_user.id) if message.from_user else None
    await message.answer(t("text_only", lang))
