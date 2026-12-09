"""Telegram side of the Mini App: menu button and messages after a Mini App order."""

import logging

from aiogram.fsm.storage.base import StorageKey
from aiogram.types import MenuButtonWebApp, WebAppInfo

from app.bot.handlers.checkout import Checkout
from app.bot.instance import bot, dp
from app.bot.texts import t
from app.core.config import settings
from app.db.models import Order, Payment
from app.services.catalog import money
from app.services.payments import payment_text

logger = logging.getLogger(__name__)


def webapp_info() -> WebAppInfo | None:
    return WebAppInfo(url=settings.WEBAPP_URL) if settings.WEBAPP_URL else None


async def setup_menu_button() -> None:
    """Show the Mini App as the bot's menu button (left of the message field) for every chat."""
    info = webapp_info()
    if info is None:
        return
    try:
        await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Do'kon", web_app=info))
    except Exception as exc:  # noqa: BLE001 - a bad URL must not stop the bot
        logger.warning("Could not set Mini App menu button: %s", exc)


async def after_webapp_order(
    telegram_id: int, order: Order, lang: str, card: str, holder: str, payment: Payment | None = None
) -> None:
    """Confirm the order in the chat. Card: TolovAPI details, or (without TolovAPI) wait for a receipt photo."""
    if not settings.BOT_TOKEN:
        return
    try:
        await bot.send_message(telegram_id, t("order_created", lang, id=order.id))
        if payment is not None:
            await bot.send_message(telegram_id, payment_text(payment, order, lang))
        elif order.payment_method == "card":
            key = StorageKey(bot_id=bot.id, chat_id=telegram_id, user_id=telegram_id)
            await dp.storage.set_state(key, Checkout.receipt.state)
            await dp.storage.set_data(key, {"order_id": order.id})
            await bot.send_message(telegram_id, t("pay_card", lang, card=card, holder=holder, total=money(order.total)))
    except Exception as exc:  # noqa: BLE001 - user may have blocked the bot; the order itself is saved
        logger.warning("Could not message customer %s about order #%s: %s", telegram_id, order.id, exc)
