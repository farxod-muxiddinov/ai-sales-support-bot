from functools import cache

from aiogram import Router

from bot.handlers import admin, chat, common, leads


@cache
def build_router() -> Router:
    """Build the router tree once (aiogram routers can be attached only once).

    Order matters: the catch-all AI chat router must be last.
    """
    root = Router(name="root")
    root.include_routers(common.router, admin.router, leads.router, chat.router)
    return root
