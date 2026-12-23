"""Drive the real dispatcher with fake Telegram updates: catalog → buy → checkout → order."""

import itertools
from datetime import datetime
from html import unescape

import pytest
from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.methods import TelegramMethod
from aiogram.types import CallbackQuery, Chat, Contact, Message, Update, User
from sqlalchemy import select

from app.bot.handlers.shop import book_caption
from app.bot.setup import setup_dispatcher
from app.db.models import Book, Customer, Order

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


async def _customer(session) -> Customer:
    session.expire_all()
    return (await session.execute(select(Customer).where(Customer.telegram_id == USER.id))).scalar_one()


async def test_buy_now_checkout_creates_order(tg, session):
    bot, dp, s = tg
    book = (await session.execute(select(Book).where(Book.title == "Alkimyogar"))).scalar_one()
    for upd in [
        msg("/start"), cb("lang:uz"), msg(contact=Contact(phone_number="998901234567", first_name="Ali")),
        msg("📚 Katalog"), cb(f"book:{book.id}"), cb(f"buy:{book.id}"),
        # name (from Telegram) and phone (registration) are known: checkout starts at delivery
        cb("dl:delivery"), msg("Toshkent, Yunusobod 4-12"), cb("pay:card"), cb("ok:yes"),
    ]:
        await dp.feed_update(bot, upd)
    order = (await session.execute(select(Order))).scalar_one()
    assert order.full_name == "Ali" and order.phone == "+998901234567"
    assert order.total == 55000 + 25000 and order.address.startswith("Toshkent")
    texts = "\n".join(s.texts())
    assert "Raqamingiz saqlandi" in texts and "Ismingizni yozing" not in texts
    assert "Buyurtmani tekshiring" in texts and f"#{order.id} qabul qilindi" in texts and "8600" in texts


async def test_saved_address_is_offered_and_reused(tg, session):
    bot, dp, s = tg
    book = (await session.execute(select(Book).where(Book.title == "Alkimyogar"))).scalar_one()
    start = [cb(f"buy:{book.id}"), cb("dl:delivery")]
    finish = [cb("pay:cash"), cb("ok:yes")]
    for upd in [msg("/start"), cb("lang:uz"), msg("901234567"), *start]:
        await dp.feed_update(bot, upd)
    assert "oldingi manzil" not in "\n".join(s.texts())  # nothing saved yet
    for upd in [msg("Yunusobod 4-12"), *finish, *start]:
        await dp.feed_update(bot, upd)
    first = (await session.execute(select(Order))).scalar_one()
    button = s.calls[-1].reply_markup.inline_keyboard[0][0]
    assert button.text == "📍 Yunusobod 4-12" and button.callback_data == f"addr:{first.id}"
    for upd in [cb(button.callback_data), *finish]:
        await dp.feed_update(bot, upd)
    assert [o.address for o in (await session.execute(select(Order))).scalars()] == ["Yunusobod 4-12"] * 2


async def test_saved_address_of_another_customer_is_refused(tg, session):
    bot, dp, s = tg
    stranger = Customer(telegram_id=999)
    session.add(stranger)
    await session.flush()
    order = Order(customer_id=stranger.id, address="Begona manzil")
    session.add(order)
    await session.commit()
    book = (await session.execute(select(Book).where(Book.title == "Alkimyogar"))).scalar_one()
    for upd in [msg("/start"), cb("lang:uz"), msg("901234567"), cb(f"buy:{book.id}"), cb("dl:delivery")]:
        await dp.feed_update(bot, upd)
    s.calls.clear()
    await dp.feed_update(bot, cb(f"addr:{order.id}"))
    assert "To'lov usulini" not in "\n".join(s.texts())


def test_book_caption_is_safe_html_within_limit():
    book = Book(title="A < B & C", author="", description="<b>&" * 500, price=1000, stock=1, language="uz", cover_type="")
    caption = book_caption(book, "uz")
    assert "A &lt; B &amp; C" in caption and "<b>&" not in caption
    assert len(unescape(caption)) < 1024


async def test_start_asks_language_and_phone_only_once(tg, session):
    bot, dp, s = tg
    for upd in [msg("/start"), cb("lang:ru"), msg("90 123 45 67")]:
        await dp.feed_update(bot, upd)
    customer = await _customer(session)
    assert customer.lang_chosen and customer.language == "ru" and customer.phone == "+998901234567"

    s.calls.clear()
    await dp.feed_update(bot, msg("/start"))
    texts = "\n".join(s.texts())
    assert "Выберите язык" not in texts and "номер телефона" not in texts
    assert "Добро пожаловать" in texts  # straight to the menu, in the saved language


async def test_start_asks_only_missing_phone(tg, session):
    bot, dp, s = tg
    await dp.feed_update(bot, msg("/start"))
    await dp.feed_update(bot, cb("lang:uz"))
    await dp.feed_update(bot, msg("📚 Katalog"))  # skipped the phone question
    s.calls.clear()
    await dp.feed_update(bot, msg("/start"))
    texts = "\n".join(s.texts())
    assert "Tilni tanlang" not in texts and "telefon raqamingizni" in texts
    await dp.feed_update(bot, msg("bad"))
    assert "Raqam noto'g'ri" in "\n".join(s.texts())
    assert (await _customer(session)).phone is None


async def test_cart_checkout_and_menu_cancels_flow(tg, session):
    bot, dp, s = tg
    book = (await session.execute(select(Book).where(Book.title == "Atom odatlar"))).scalar_one()
    for upd in [msg("/start"), cb("lang:ru"), cb(f"add:{book.id}"), cb(f"add:{book.id}"), msg("🛒 Корзина"), cb("cart:checkout")]:
        await dp.feed_update(bot, upd)
    texts = "\n".join(s.texts())
    assert "× 2" in texts and "Отправьте номер телефона" in texts  # phone still unknown: asked in checkout
    # pressing a menu button in the middle of checkout leaves the flow
    await dp.feed_update(bot, msg("📦 Мои заказы"))
    assert (await session.execute(select(Order))).first() is None
    for upd in [cb("cart:checkout"), msg("+998 90 123 45 67"), cb("dl:pickup"), cb("pay:cash"), cb("ok:yes")]:
        await dp.feed_update(bot, upd)
    order = (await session.execute(select(Order))).scalar_one()
    assert order.total == 158000 and order.delivery_type == "pickup" and order.payment_method == "cash"
    assert "Ваш заказ" in "\n".join(s.texts())
    assert (await _customer(session)).phone == "+998901234567"  # saved for next time
