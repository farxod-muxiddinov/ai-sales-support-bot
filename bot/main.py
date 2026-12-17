"""Entry point: python -m bot.main"""

from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from bot.ai import Assistant, load_knowledge
from bot.config import load_settings
from bot.db import Database
from bot.handlers import build_router
from bot.throttle import Throttle


async def main() -> None:
    settings = load_settings()
    knowledge = load_knowledge(settings.knowledge_dir)

    db = Database(settings.db_path)
    assistant = Assistant(
        knowledge,
        model=settings.claude_model,
        effort=settings.claude_effort,
        history_turns=settings.history_turns,
    )

    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    # Objects passed here are injected into handlers by parameter name.
    dp = Dispatcher(
        settings=settings,
        db=db,
        assistant=assistant,
        throttle=Throttle(settings.rate_limit_seconds),
    )
    dp.include_router(build_router())

    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Main menu"),
            BotCommand(command="language", description="Change language"),
            BotCommand(command="cancel", description="Cancel the current form"),
        ]
    )
    logging.info("Bot started for %s using %s", assistant.company, settings.claude_model)
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        stream=sys.stdout,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    asyncio.run(main())
