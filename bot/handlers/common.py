"""/start, language selection and cancel."""

from __future__ import annotations

from aiogram import F, Router, html
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.ai import Assistant
from bot.db import Database
from bot.i18n import LANGUAGES, all_variants, t
from bot.keyboards import language_keyboard, main_menu

router = Router(name="common")


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, db: Database, assistant: Assistant) -> None:
    await state.clear()
    user = message.from_user
    if user is None:
        return
    await db.upsert_user(user.id, user.username, user.full_name)
    assistant.reset(user.id)
    lang = await db.get_lang(user.id)
    if lang is None:
        await message.answer(
            " / ".join(t("choose_language", code) for code in LANGUAGES),
            reply_markup=language_keyboard(),
        )
        return
    await message.answer(
        t("welcome", lang, name=html.quote(user.first_name), company=html.quote(assistant.company)),
        reply_markup=main_menu(lang),
    )


@router.message(Command("language"))
@router.message(F.text.in_(all_variants("btn_language")))
async def ask_language(message: Message, db: Database) -> None:
    lang = await db.get_lang(message.from_user.id) if message.from_user else None
    await message.answer(t("choose_language", lang), reply_markup=language_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def set_language(callback: CallbackQuery, db: Database, assistant: Assistant) -> None:
    code = (callback.data or "").split(":", 1)[1]
    if code not in LANGUAGES:
        await callback.answer()
        return
    user = callback.from_user
    await db.upsert_user(user.id, user.username, user.full_name)
    await db.set_lang(user.id, code)
    await callback.answer(LANGUAGES[code])
    if isinstance(callback.message, Message):
        await callback.message.answer(
            t("welcome", code, name=html.quote(user.first_name), company=html.quote(assistant.company)),
            reply_markup=main_menu(code),
        )


@router.message(Command("cancel"))
@router.message(F.text.in_(all_variants("btn_cancel")))
async def cancel(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    lang = await db.get_lang(message.from_user.id) if message.from_user else None
    await message.answer(t("cancelled", lang), reply_markup=main_menu(lang))
