"""Drive the real dispatcher with fake Telegram updates: catalog → buy → checkout → order."""

import itertools
from datetime import datetime

import pytest
from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.methods import TelegramMethod
from aiogram.types import CallbackQuery, Chat, Contact, Message, Update, User
from sqlalchemy import select

from app.bot.setup import setup_dispatcher
from app.db.models import Book, Order

USER = User(id=555, is_bot=False, first_name="Ali")
CHAT = Chat(id=555, type="private")
ids = itertools.count(1)


class FakeSession(BaseSession):
    def __init__(self) -> None:
        super().__init__()
        self.calls: list[TelegramMethod] = []

    async def make_request(self, bot, method, timeout=None):  # type: ignore[override]  # noqa: ASYNC109
        self.calls.append(method)
        name = type(method).__name__
        if name.startswith("Send") or name.startswith("Edit"):
            return Message(message_id=next(ids), date=datetime.now(), chat=CHAT, text=getattr(method, "text", None) or "")
        return True

    async def close(self) -> None: ...

    async def stream_content(self, *a, **k):  # pragma: no cover
        yield b""

    def texts(self) -> list[str]:
        return [getattr(c, "text", None) or getattr(c, "caption", None) or "" for c in self.calls]


_dp: Dispatcher | None = None


@pytest.fixture
def tg():
    global _dp
    if _dp is None:  # routers are module-level and can be attached only once
        _dp = Dispatcher(storage=MemoryStorage())
        setup_dispatcher(_dp)
    session = FakeSession()
    return Bot("123456:TEST", session=session), _dp, session


def msg(text=None, contact=None) -> Update:
    m = Message(message_id=next(ids), date=datetime.now(), chat=CHAT, from_user=USER, text=text, contact=contact)
    return Update(update_id=next(ids), message=m)


def cb(data: str) -> Update:
    m = Message(message_id=next(ids), date=datetime.now(), chat=CHAT, text="x")
    return Update(update_id=next(ids), callback_query=CallbackQuery(id=str(next(ids)), from_user=USER, chat_instance="c", message=m, data=data))


async def test_buy_now_checkout_creates_order(tg, session):
    bot, dp, s = tg
    book = (await session.execute(select(Book).where(Book.title == "Alkimyogar"))).scalar_one()
    for upd in [
        msg("/start"), cb("lang:uz"), msg("📚 Katalog"), cb(f"book:{book.id}"), cb(f"buy:{book.id}"),
        msg("Ali Valiyev"), msg(contact=Contact(phone_number="998901234567", first_name="Ali")),
        cb("dl:delivery"), msg("Toshkent, Yunusobod 4-12"), cb("pay:card"), cb("ok:yes"),
    ]:
        await dp.feed_update(bot, upd)
    order = (await session.execute(select(Order))).scalar_one()
    assert order.full_name == "Ali Valiyev" and order.phone == "+998901234567"
    assert order.total == 55000 + 25000 and order.address.startswith("Toshkent")
    texts = "\n".join(s.texts())
    assert "Buyurtmani tekshiring" in texts and f"#{order.id} qabul qilindi" in texts and "8600" in texts


async def test_cart_checkout_and_menu_cancels_flow(tg, session):
    bot, dp, s = tg
    book = (await session.execute(select(Book).where(Book.title == "Atom odatlar"))).scalar_one()
    for upd in [msg("/start"), cb("lang:ru"), cb(f"add:{book.id}"), cb(f"add:{book.id}"), msg("🛒 Корзина"), cb("cart:checkout")]:
        await dp.feed_update(bot, upd)
    assert "× 2" in "\n".join(s.texts())
    # pressing a menu button in the middle of checkout leaves the flow
    await dp.feed_update(bot, msg("📦 Мои заказы"))
    await dp.feed_update(bot, msg("Вася"))  # would have been taken as the name otherwise
    assert (await session.execute(select(Order))).first() is None
    for upd in [cb("cart:checkout"), msg("Вася"), msg("+998 90 123 45 67"), cb("dl:pickup"), cb("pay:cash"), cb("ok:yes")]:
        await dp.feed_update(bot, upd)
    order = (await session.execute(select(Order))).scalar_one()
    assert order.total == 158000 and order.delivery_type == "pickup" and order.payment_method == "cash"
    assert "Ваш заказ" in "\n".join(s.texts())
