"""Notifications to the shop's Telegram admin group."""

import logging

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.bot.instance import bot
from app.core.config import settings
from app.db.models import Customer, Order
from app.services.catalog import money
from app.services.orders import find_location, order_summary

logger = logging.getLogger(__name__)


def order_admin_keyboard(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"adm:st:{order_id}:confirmed"),
                InlineKeyboardButton(text="🚚 Yo'lga chiqdi", callback_data=f"adm:st:{order_id}:shipped"),
            ],
            [
                InlineKeyboardButton(text="📦 Yetkazildi", callback_data=f"adm:st:{order_id}:delivered"),
                InlineKeyboardButton(text="❌ Bekor", callback_data=f"adm:st:{order_id}:cancelled"),
            ],
            # payment is recorded separately from the status (see orders.set_status)
            [InlineKeyboardButton(text="💰 To'lov keldi", callback_data=f"adm:paid:{order_id}")],
        ]
    )


def customer_link(customer: Customer) -> str:
    if customer.platform == "instagram":
        return f"Instagram ID {customer.instagram_id}"
    if customer.username:
        return f"@{customer.username}"
    return f"tg://user?id={customer.telegram_id}"


async def send_to_admins(text: str, markup: InlineKeyboardMarkup | None = None) -> None:
    if not settings.BOT_TOKEN or not settings.ADMIN_GROUP_ID:
        logger.info("Admin notification (no group configured): %s", text)
        return
    try:
        await bot.send_message(settings.ADMIN_GROUP_ID, text, reply_markup=markup)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to notify admin group: %s", exc)


async def notify_new_order(order: Order) -> None:
    channel = "📸 Instagram" if order.channel == "instagram" else "✈️ Telegram"
    text = (
        f"🔔 YANGI BUYURTMA ({channel})\n\n"
        f"{order_summary(order)}\n\n"
        f"👤 {order.full_name}\n📞 {order.phone}\n🔗 {customer_link(order.customer)}"
    )
    if order.note:
        text += f"\n📝 {order.note}"
    await send_to_admins(text, order_admin_keyboard(order.id))
    point = find_location(order.address) if order.delivery_type == "delivery" else None
    if point and settings.BOT_TOKEN and settings.ADMIN_GROUP_ID:
        try:  # a real map pin under the order, like a location sent in Telegram
            await bot.send_location(settings.ADMIN_GROUP_ID, latitude=point[0], longitude=point[1])
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to send order location: %s", exc)


async def notify_needs_human(customer: Customer, message: str, channel: str) -> None:
    name = customer.full_name or customer.username or customer_link(customer)
    await send_to_admins(
        f"🙋 Operator kerak ({channel})\n👤 {name} — {customer_link(customer)}\n\n💬 {message[:800]}\n\n"
        "Admin panel → Chatlar bo'limidan javob yozing."
    )


async def send_receipt(order: Order, file_id: str, is_photo: bool) -> None:
    if not settings.BOT_TOKEN or not settings.ADMIN_GROUP_ID:
        return
    caption = f"🧾 Chek: buyurtma #{order.id}\n💰 {money(order.total)}\n👤 {order.full_name}, {order.phone}"
    try:
        if is_photo:
            await bot.send_photo(settings.ADMIN_GROUP_ID, file_id, caption=caption, reply_markup=order_admin_keyboard(order.id))
        else:
            await bot.send_document(settings.ADMIN_GROUP_ID, file_id, caption=caption, reply_markup=order_admin_keyboard(order.id))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to forward receipt: %s", exc)
