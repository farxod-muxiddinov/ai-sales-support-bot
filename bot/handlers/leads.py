"""Booking form: name -> phone -> request. Admins get notified instantly."""

from __future__ import annotations

import logging

from aiogram import Bot, F, Router, html
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from bot.config import Settings
from bot.db import Database
from bot.i18n import all_variants, t
from bot.keyboards import cancel_keyboard, main_menu, phone_keyboard
from bot.validators import clean_text, normalize_phone

log = logging.getLogger(__name__)
router = Router(name="leads")


class LeadForm(StatesGroup):
    name = State()
    phone = State()
    request = State()


@router.message(F.text.in_(all_variants("btn_book")))
async def start_booking(message: Message, state: FSMContext, db: Database) -> None:
    lang = await db.get_lang(message.from_user.id) if message.from_user else None
    await state.set_state(LeadForm.name)
    await state.update_data(lang=lang)
    await message.answer(t("lead_ask_name", lang), reply_markup=cancel_keyboard(lang))


@router.message(LeadForm.name, F.text)
async def got_name(message: Message, state: FSMContext) -> None:
    lang = (await state.get_data()).get("lang")
    name = clean_text(message.text, limit=80)
    if not name:
        await message.answer(t("lead_ask_name", lang))
        return
    await state.update_data(name=name)
    await state.set_state(LeadForm.phone)
    await message.answer(t("lead_ask_phone", lang), reply_markup=phone_keyboard(lang))


@router.message(LeadForm.phone, F.contact)
@router.message(LeadForm.phone, F.text)
async def got_phone(message: Message, state: FSMContext) -> None:
    lang = (await state.get_data()).get("lang")
    raw = message.contact.phone_number if message.contact else (message.text or "")
    phone = normalize_phone(raw)
    if phone is None:
        await message.answer(t("lead_bad_phone", lang), reply_markup=phone_keyboard(lang))
        return
    await state.update_data(phone=phone)
    await state.set_state(LeadForm.request)
    await message.answer(t("lead_ask_service", lang), reply_markup=cancel_keyboard(lang))


@router.message(LeadForm.request, F.text)
async def got_request(
    message: Message, state: FSMContext, db: Database, settings: Settings, bot: Bot
) -> None:
    data = await state.get_data()
    lang = data.get("lang")
    request = clean_text(message.text)
    if not request or message.from_user is None:
        await message.answer(t("lead_ask_service", lang))
        return
    await state.clear()

    lead_id = await db.add_lead(message.from_user.id, data["name"], data["phone"], request, lang)
    await message.answer(
        t("lead_done", lang, name=html.quote(data["name"]), lead_id=lead_id),
        reply_markup=main_menu(lang),
    )

    user = message.from_user
    username = f"@{user.username}" if user.username else f"id {user.id}"
    notice = (
        f"🆕 <b>New lead #{lead_id}</b>\n"
        f"👤 {html.quote(data['name'])} ({html.quote(username)})\n"
        f"📱 {html.quote(data['phone'])}\n"
        f"📝 {html.quote(request)}\n"
        f"🌐 {lang or '-'}"
    )
    for admin_id in settings.admin_ids:
        try:
            await bot.send_message(admin_id, notice)
        except TelegramAPIError as e:
            log.warning("Could not notify admin %s: %s", admin_id, e)


@router.message(LeadForm.name)
@router.message(LeadForm.request)
async def form_needs_text(message: Message, state: FSMContext) -> None:
    lang = (await state.get_data()).get("lang")
    await message.answer(t("text_only", lang))
