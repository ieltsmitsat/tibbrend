"""Tashkent deliveries: which orders couriers see, who took them, and messages to the courier bot."""

import logging
import re

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.instance import courier_bot
from app.core.config import settings
from app.db.models import Order
from app.services import orders, shop_settings
from app.services.catalog import money
from app.services.notify import customer_link

logger = logging.getLogger(__name__)

# waiting for a courier: confirmed by the shop (or already marked "shipped" by an admin) and not taken yet
FREE = (Order.delivery_type == "delivery", Order.courier_id.is_(None), Order.status.in_(("confirmed", "shipped")))


async def courier_ids(session: AsyncSession) -> set[int]:
    cfg = await shop_settings.get_all(session)
    return {int(x) for x in re.findall(r"\d+", cfg["courier_ids"])}


async def list_orders(session: AsyncSession, courier_id: int | None = None) -> list[Order]:
    """Oldest first: orders waiting for a courier, or the ones this courier is delivering now."""
    where = FREE if courier_id is None else (Order.courier_id == courier_id, Order.status == "shipped")
    # shortcut: 50 orders fit one keyboard, the next ones appear as these are taken; add pages if that is not enough
    return list((await session.execute(select(Order).where(*where).order_by(Order.id).limit(50))).scalars())


async def take(session: AsyncSession, order_id: int, courier_id: int) -> Order | None:
    """One conditional UPDATE, so two couriers can never both take the same order. None = no longer free."""
    result = await session.execute(
        update(Order).where(Order.id == order_id, *FREE).values(courier_id=courier_id, status="shipped")
    )
    await session.commit()
    return await orders.get_order(session, order_id) if result.rowcount == 1 else None  # type: ignore[attr-defined]


async def deliver(session: AsyncSession, order_id: int, courier_id: int) -> Order | None:
    order = await orders.get_order(session, order_id)
    if order is None or order.courier_id != courier_id or order.status != "shipped":
        return None
    return await orders.set_status(session, order_id, "delivered")


def order_card(order: Order) -> str:
    """Everything the courier needs: who, where, what is inside and how much money to collect."""
    lines = [
        f"🧾 Buyurtma #{order.id} — {orders.status_label(order.status)}",
        "",
        f"👤 {order.full_name}",
        f"📞 {order.phone}",
        f"🔗 {customer_link(order.customer)}",
        f"📍 {orders.address_text(order.address) or 'Manzil faqat xaritada belgilangan'}",
    ]
    if order.note:
        lines.append(f"📝 {order.note}")
    lines += ["", "📚 Kitoblar:", *(f"• {i.title} × {i.quantity}" for i in order.items), ""]
    if order.is_paid:
        lines.append(f"✅ To'langan ({money(order.total)}), mijozdan pul olinmaydi")
    elif order.payment_method == "cash":
        lines.append(f"💵 Mijozdan naqd olinadi: {money(order.total)}")
    else:
        lines.append(f"⚠️ Karta to'lovi hali tasdiqlanmagan: {money(order.total)}. Do'kondan aniqlang")
    return "\n".join(lines)


def order_kb(order: Order) -> InlineKeyboardMarkup:
    rows = []
    point = orders.find_location(order.address)
    if point:
        rows.append([InlineKeyboardButton(text="🗺 Xaritada ochish", url=f"https://maps.google.com/?q={point[0]},{point[1]}")])
    if order.courier_id is None:
        rows.append([InlineKeyboardButton(text="✅ Buyurtmani olaman", callback_data=f"take:{order.id}")])
    elif order.status == "shipped":
        rows.append([InlineKeyboardButton(text="📦 Yetkazildi", callback_data=f"done:{order.id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def order_status_changed(session: AsyncSession, order: Order) -> None:
    """The shop changed an order: offer it to every courier, or warn the one who carries a cancelled order."""
    if not settings.COURIER_BOT_TOKEN or order.delivery_type != "delivery":
        return
    if order.status in ("confirmed", "shipped") and order.courier_id is None:
        targets, text, markup = await courier_ids(session), "🔔 YANGI BUYURTMA\n\n" + order_card(order), order_kb(order)
    elif order.status == "cancelled" and order.courier_id is not None:
        targets, text, markup = {order.courier_id}, f"❌ Buyurtma #{order.id} bekor qilindi, yetkazmang.", None
    else:
        return
    for chat_id in targets:
        try:
            await courier_bot.send_message(chat_id, text, reply_markup=markup)
        except Exception as exc:  # noqa: BLE001 - one courier who blocked the bot must not stop the others
            logger.warning("Could not message courier %s about order #%s: %s", chat_id, order.id, exc)
