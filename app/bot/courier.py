"""Courier bot (its own token): Tashkent orders to deliver, for couriers listed in the admin panel only."""

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware, Dispatcher, F, Router
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    TelegramObject,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Order
from app.db.session import SessionLocal
from app.services import courier, customer_notify, notify, orders
from app.services.catalog import money

router = Router(name="courier")

BTN_FREE = "📋 Yangi buyurtmalar"
BTN_MINE = "🚚 Mening buyurtmalarim"
MENU = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=BTN_FREE), KeyboardButton(text=BTN_MINE)]], resize_keyboard=True)


class CourierOnly(BaseMiddleware):
    """Orders hold customers' phones and addresses: only listed couriers, only in a private chat."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user, chat = data.get("event_from_user"), data.get("event_chat")
        if user is None or chat is None or chat.type != "private":
            return None
        async with SessionLocal() as session:
            if user.id not in await courier.courier_ids(session):
                await event.answer(f"Bu bot faqat kuryerlar uchun.\nSizning ID raqamingiz: {user.id}\nUni do'kon adminiga yuboring.")  # type: ignore[attr-defined]
                return None
            data["session"] = session
            return await handler(event, data)


def setup_courier_dispatcher(dp: Dispatcher) -> None:
    dp.message.outer_middleware(CourierOnly())
    dp.callback_query.outer_middleware(CourierOnly())
    dp.include_router(router)


def _list_kb(rows: list[Order]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"#{o.id} · {money(o.total)} · {' '.join(orders.address_text(o.address).split())[:35] or '📍 xaritada'}",
                    callback_data=f"open:{o.id}",
                )
            ]
            for o in rows
        ]
    )


@router.message(F.text == BTN_FREE)
async def free_orders(message: Message, session: AsyncSession) -> None:
    rows = await courier.list_orders(session)
    if rows:
        await message.answer("Kuryer kutayotgan buyurtmalar:", reply_markup=_list_kb(rows))
    else:
        await message.answer("Hozircha yangi buyurtma yo'q.", reply_markup=MENU)


@router.message(F.text == BTN_MINE)
async def my_orders(message: Message, session: AsyncSession) -> None:
    rows = await courier.list_orders(session, message.chat.id)
    if rows:
        await message.answer("Siz yetkazayotgan buyurtmalar:", reply_markup=_list_kb(rows))
    else:
        await message.answer("Sizda yetkaziladigan buyurtma yo'q.", reply_markup=MENU)


@router.message()
async def menu(message: Message) -> None:
    await message.answer("Yangi buyurtma tasdiqlansa, shu yerga xabar keladi.", reply_markup=MENU)


async def _show(call: CallbackQuery, order: Order) -> None:
    """Replace the message the button was on, so an old "take" button does not stay in the chat."""
    if isinstance(call.message, Message):
        await call.message.edit_text(courier.order_card(order), reply_markup=courier.order_kb(order))
    elif call.message is not None:  # older than 48 hours: Telegram does not allow editing it
        await call.message.answer(courier.order_card(order), reply_markup=courier.order_kb(order))


@router.callback_query(F.data.startswith("open:"))
async def open_order(call: CallbackQuery, session: AsyncSession) -> None:
    order_id = int((call.data or "").split(":")[1])
    visible = await courier.list_orders(session) + await courier.list_orders(session, call.from_user.id)
    order = await orders.get_order(session, order_id) if order_id in {o.id for o in visible} else None
    if order is None or call.message is None:
        await call.answer("Bu buyurtma endi ro'yxatda yo'q", show_alert=True)
        return
    await call.answer()
    await call.message.answer(courier.order_card(order), reply_markup=courier.order_kb(order))


@router.callback_query(F.data.startswith("take:"))
async def take_order(call: CallbackQuery, session: AsyncSession) -> None:
    order = await courier.take(session, int((call.data or "").split(":")[1]), call.from_user.id)
    if order is None:
        await call.answer("Kechikdingiz: buyurtma olingan yoki bekor qilingan", show_alert=True)
        return
    await call.answer("Buyurtma sizda")
    await customer_notify.order_status_changed(order)
    await notify.send_to_admins(f"🚚 #{order.id} — kuryer {call.from_user.full_name} oldi")
    await _show(call, order)


@router.callback_query(F.data.startswith("done:"))
async def order_delivered(call: CallbackQuery, session: AsyncSession) -> None:
    order = await courier.deliver(session, int((call.data or "").split(":")[1]), call.from_user.id)
    if order is None:
        await call.answer("Bu buyurtma sizda emas yoki holati o'zgargan", show_alert=True)
        return
    await call.answer("Rahmat!")
    await customer_notify.order_status_changed(order)
    await notify.send_to_admins(f"📦 #{order.id} — kuryer {call.from_user.full_name} yetkazdi")
    await _show(call, order)
