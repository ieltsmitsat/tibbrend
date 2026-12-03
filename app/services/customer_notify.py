"""Messages to a customer on whichever channel they use (status updates, operator replies)."""

import logging

from app.bot.instance import bot
from app.core.config import settings
from app.db.models import Customer, Order
from app.services.orders import status_label

logger = logging.getLogger(__name__)


async def send_text(customer: Customer, text: str) -> bool:
    try:
        if customer.platform == "instagram" and customer.instagram_id:
            from app.services.instagram.client import instagram

            return await instagram.send_text(customer.instagram_id, text)
        if customer.telegram_id and settings.BOT_TOKEN:
            await bot.send_message(customer.telegram_id, text)
            return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not message customer %s: %s", customer.id, exc)
    return False


async def order_status_changed(order: Order) -> None:
    lang = order.customer.language or "uz"
    text = (
        f"Статус заказа #{order.id}: {status_label(order.status, 'ru')}"
        if lang == "ru"
        else f"Buyurtma #{order.id} holati: {status_label(order.status, 'uz')}"
    )
    await send_text(order.customer, text)
