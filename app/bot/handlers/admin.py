"""Order status buttons in the admin group, plus /stats for admins."""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import Order
from app.services import courier, customer_notify, orders

router = Router(name="admin")


def _is_admin(user_id: int | None, chat_id: int | None) -> bool:
    return (user_id in settings.admin_ids) or (
        settings.ADMIN_GROUP_ID is not None and chat_id == settings.ADMIN_GROUP_ID
    )


@router.callback_query(F.data.startswith("adm:st:"))
async def change_status(call: CallbackQuery, session: AsyncSession) -> None:
    chat_id = call.message.chat.id if call.message else None
    if not _is_admin(call.from_user.id, chat_id):
        await call.answer("Ruxsat yo'q", show_alert=True)
        return
    _, _, order_id, status = (call.data or "").split(":")
    try:
        order = await orders.set_status(session, int(order_id), status)
    except orders.OrderError as exc:
        await call.answer(str(exc), show_alert=True)
        return
    await customer_notify.order_status_changed(order)
    await courier.order_status_changed(session, order)
    who = call.from_user.full_name
    await call.answer(orders.status_label(status))
    if call.message is not None:
        await call.message.reply(f"#{order.id} → {orders.status_label(status)} ({who})")  # type: ignore[union-attr]


@router.message(Command("stats"))
async def stats(message: Message, session: AsyncSession) -> None:
    if not _is_admin(message.from_user.id if message.from_user else None, message.chat.id):
        return
    rows = (await session.execute(select(Order.status, func.count(), func.sum(Order.total)).group_by(Order.status))).all()
    if not rows:
        await message.answer("Hali buyurtma yo'q.")
        return
    lines = [f"{orders.status_label(s)}: {c} ta, {int(total or 0):,} so'm".replace(",", " ") for s, c, total in rows]
    await message.answer("📊 Buyurtmalar:\n" + "\n".join(lines))
