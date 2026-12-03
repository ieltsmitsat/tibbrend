"""Wire routers and middleware into the dispatcher."""

from aiogram import Dispatcher

from app.bot.handlers import admin, ai_chat, checkout, shop
from app.bot.middleware import DbMiddleware


def setup_dispatcher(dp: Dispatcher) -> None:
    dp.update.outer_middleware(DbMiddleware())
    # order matters: menu buttons first, then checkout states, AI chat catches everything else
    dp.include_router(admin.router)
    dp.include_router(shop.router)
    dp.include_router(checkout.router)
    dp.include_router(ai_chat.router)
