"""Admin-only commands: /stats and /leads (CSV export)."""

from __future__ import annotations

from datetime import datetime, timezone

from aiogram import Router
from aiogram.filters import Command, Filter
from aiogram.types import BufferedInputFile, Message

from bot.config import Settings
from bot.db import Database

router = Router(name="admin")


class IsAdmin(Filter):
    async def __call__(self, message: Message, settings: Settings) -> bool:
        return message.from_user is not None and message.from_user.id in settings.admin_ids


router.message.filter(IsAdmin())


@router.message(Command("admin"))
async def admin_help(message: Message) -> None:
    await message.answer(
        "<b>Admin panel</b>\n"
        "/stats - users, questions and leads\n"
        "/leads - download all leads as CSV (opens in Excel)"
    )


@router.message(Command("stats"))
async def stats(message: Message, db: Database) -> None:
    s = await db.stats()
    await message.answer(
        "📊 <b>Statistics</b>\n"
        f"👥 Users: {s.users} (today +{s.users_today})\n"
        f"💬 AI questions: {s.questions}\n"
        f"📝 Leads: {s.leads} (today +{s.leads_today})"
    )


@router.message(Command("leads"))
async def export_leads(message: Message, db: Database) -> None:
    data = await db.leads_csv()
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    await message.answer_document(
        BufferedInputFile(data, filename=f"leads_{stamp}.csv"),
        caption="All leads",
    )
