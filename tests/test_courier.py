"""Courier bot: only listed couriers, only Tashkent courier orders, one courier per order."""

import pytest
from aiogram import Bot, Dispatcher
from aiogram.types import CallbackQuery, Chat, Update, User
from sqlalchemy import select
from test_telegram_flow import FakeSession, cb, ids, msg, tg  # noqa: F401 - tg is a fixture

from app.bot.courier import BTN_FREE, BTN_MINE, setup_courier_dispatcher
from app.core.config import settings
from app.db.models import Book, Order
from app.services import courier, customers, orders, payments, shop_settings
from app.services.ai.sales_agent import SalesAgent

_dp: Dispatcher | None = None


@pytest.fixture
async def bot(session, monkeypatch):
    """Courier bot with couriers 1 and 2; returns act(user_id, text or callback data) -> calls made to Telegram."""
    global _dp
    if _dp is None:  # the router is module-level and can be attached only once
        _dp = Dispatcher()
        setup_courier_dispatcher(_dp)
    await shop_settings.update(session, {"courier_ids": "1, 2"})
    fake = FakeSession()
    courier_bot = Bot("654321:COURIER", session=fake)
    monkeypatch.setattr(courier, "courier_bot", courier_bot)
    monkeypatch.setattr(settings, "COURIER_BOT_TOKEN", "654321:COURIER")

    async def act(user_id, text=None, data=None, chat_type="private"):
        fake.calls.clear()
        user = User(id=user_id, is_bot=False, first_name=f"Kuryer{user_id}")
        base = msg(text or "x").message.model_copy(update={"chat": Chat(id=user_id, type=chat_type), "from_user": user})
        call = CallbackQuery(id="1", from_user=user, chat_instance="c", message=base, data=data) if data else None
        await _dp.feed_update(courier_bot, Update(update_id=next(ids), message=None if call else base, callback_query=call))
        return fake

    act.fake = fake
    return act


async def make_order(session, delivery_type="delivery", status="confirmed", pay="cash"):
    c = await customers.get_or_create_telegram(session, 555, "Ali", "ali")
    b = (await session.execute(select(Book).where(Book.title == "Atom odatlar"))).scalar_one()
    address = "Chilonzor 5, 12-uy\n" + orders.location_link(41.2995, 69.2401)
    draft = orders.OrderDraft("Ali Valiyev", "+998901234567", delivery_type, address, pay, note="Eshik kodi 77")
    order = await orders.create_order(session, c, [(b, 2)], draft, "telegram")
    return await orders.set_status(session, order.id, status)


def buttons(call):
    return [b.callback_data or b.url for row in call.reply_markup.inline_keyboard for b in row]


async def test_strangers_and_groups_see_nothing(bot, session):
    order = await make_order(session)
    for kwargs in ({"text": BTN_FREE}, {"data": f"open:{order.id}"}, {"data": f"take:{order.id}"}):
        out = "\n".join((await bot(99, **kwargs)).texts())
        assert "ID raqamingiz: 99" in out and "+998901234567" not in out
    assert (await bot(1, BTN_FREE, chat_type="group")).calls == []
    await session.refresh(order)
    assert order.courier_id is None and order.status == "confirmed"


async def test_only_confirmed_courier_orders_are_listed(bot, session):
    wanted = await make_order(session)
    hidden = [await make_order(session, "post"), await make_order(session, "pickup"), await make_order(session, status="new")]
    fake = await bot(1, BTN_FREE)
    assert buttons(fake.calls[-1]) == [f"open:{wanted.id}"]
    for o in hidden:
        await bot(1, data=f"open:{o.id}")
        assert "+998901234567" not in "\n".join(bot.fake.texts())
        assert await courier.take(session, o.id, 1) is None


async def test_take_and_deliver(bot, session):
    order = await make_order(session)
    card = (await bot(1, data=f"open:{order.id}")).calls[-1]
    for part in ("Ali Valiyev", "+998901234567", "@ali", "Chilonzor 5, 12-uy", "Atom odatlar × 2", "Eshik kodi 77", "naqd olinadi: 183 000"):
        assert part in card.text.replace("\u00a0", " "), part
    assert buttons(card) == ["https://maps.google.com/?q=41.2995,69.2401", f"take:{order.id}"]

    assert buttons((await bot(1, data=f"take:{order.id}")).calls[-1])[-1] == f"done:{order.id}"
    assert "Kechikdingiz" in "\n".join((await bot(2, data=f"take:{order.id}")).texts())
    assert "sizda emas" in "\n".join((await bot(2, data=f"done:{order.id}")).texts())
    await session.refresh(order)
    assert order.courier_id == 1 and order.status == "shipped"
    assert buttons((await bot(1, BTN_MINE)).calls[-1]) == [f"open:{order.id}"]

    await bot(1, data=f"done:{order.id}")
    await session.refresh(order)
    assert order.status == "delivered"
    assert await courier.list_orders(session, 1) == []


async def test_couriers_are_told_and_admin_can_take_an_order_back(bot, session):
    order = await make_order(session)
    await courier.order_status_changed(session, order)
    assert {c.chat_id for c in bot.fake.calls} == {1, 2} and "YANGI BUYURTMA" in bot.fake.texts()[0]

    await courier.take(session, order.id, 1)
    bot.fake.calls.clear()
    await courier.order_status_changed(session, await orders.set_status(session, order.id, "cancelled"))
    assert [c.chat_id for c in bot.fake.calls] == [1] and "bekor qilindi" in bot.fake.texts()[0]

    back = await orders.set_status(session, order.id, "confirmed")
    assert back.courier_id is None and [o.id for o in await courier.list_orders(session)] == [order.id]

    bot.fake.calls.clear()
    await courier.order_status_changed(session, await make_order(session, "post"))
    assert bot.fake.calls == []


async def test_payment_received_offers_a_new_order_once(bot, session):
    order = await make_order(session, status="new", pay="card")
    await payments.mark_paid_manually(session, order.id)
    assert {c.chat_id for c in bot.fake.calls} == {1, 2} and "To'langan" in bot.fake.texts()[0]
    bot.fake.calls.clear()
    await payments.mark_paid_manually(session, order.id)
    assert bot.fake.calls == []


async def test_post_checkout_and_courier_only_in_tashkent(tg, session):  # noqa: F811
    shop_bot, dp, s = tg
    book = (await session.execute(select(Book).where(Book.title == "Alkimyogar"))).scalar_one()
    for upd in [msg("/start"), cb("lang:uz"), msg("901234567"), cb(f"buy:{book.id}"), cb("dl:delivery"),
                msg("https://maps.google.com/?q=39.65,66.96")]:  # Samarkand
        await dp.feed_update(shop_bot, upd)
    assert "faqat Toshkent shahri" in "\n".join(s.texts())
    for upd in [cb("dl:post"), msg("Samarqand sh., Registon 1")]:
        await dp.feed_update(shop_bot, upd)
    assert buttons(s.calls[-1]) == ["pay:card"]
    for upd in [cb("pay:cash"), cb("ok:yes")]:  # a cash button left from an older message does nothing
        await dp.feed_update(shop_bot, upd)
    assert (await session.execute(select(Order))).first() is None
    for upd in [cb("pay:card"), cb("ok:yes")]:
        await dp.feed_update(shop_bot, upd)
    order = (await session.execute(select(Order))).scalar_one()
    assert order.delivery_type == "post" and order.address == "Samarqand sh., Registon 1" and order.delivery_price == 25000
    assert "Pochta (BTS, UzPost)" in "\n".join(s.texts())
    assert await orders.saved_addresses(session, order.customer_id) == []  # not offered for the Tashkent courier


def test_ai_can_choose_post():
    raw = {"reply": "ok", "order": {"items": [{"book_id": 1}], "phone": "901234567", "delivery_type": "post",
                                    "payment_method": "cash"}}
    order = SalesAgent._to_reply(raw, "instagram").order
    assert order.delivery_type == "post" and order.payment_method == "card"
