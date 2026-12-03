import pytest
from sqlalchemy import select

from app.db.models import Book
from app.services import catalog, customers, orders, shop_settings


async def book(session, title):
    return (await session.execute(select(Book).where(Book.title == title))).scalar_one()


async def test_search_finds_by_keyword_and_author(session):
    found = await catalog.search(session, "atomic habits kitobi bormi?")
    assert found and found[0].title == "Atom odatlar"
    by_author = await catalog.search(session, "Qodiriy")
    assert by_author[0].title == "O'tkan kunlar"
    assert await catalog.search(session, "salom") == []


async def test_ai_context_marks_out_of_stock(session):
    ctx = await catalog.build_ai_context(session, "kichkina shahzoda")
    first_book = ctx.splitlines()[1]
    assert "Kichkina shahzoda" in first_book and "HOZIR MAVJUD EMAS" in first_book


async def test_order_reserves_stock_and_cancel_returns_it(session):
    c = await customers.get_or_create_telegram(session, 111, "Ali", "ali")
    b = await book(session, "Atom odatlar")
    draft = orders.OrderDraft("Ali", "+998901112233", "delivery", "Toshkent", "card")
    order = await orders.create_order(session, c, [(b, 2)], draft, channel="telegram")
    assert order.items_total == 158000
    assert order.delivery_price == 25000 and order.total == 183000
    assert b.stock == 18
    await orders.set_status(session, order.id, "cancelled")
    await session.refresh(b)
    assert b.stock == 20


async def test_free_delivery_threshold_and_pickup(session):
    await shop_settings.update(session, {"free_delivery_from": "100000"})
    assert await orders.calc_delivery(session, 150000, "delivery") == 0
    assert await orders.calc_delivery(session, 50000, "delivery") == 25000
    assert await orders.calc_delivery(session, 50000, "pickup") == 0


async def test_out_of_stock_rejected(session):
    c = await customers.get_or_create_telegram(session, 112, "Vali", None)
    b = await book(session, "Kichkina shahzoda")  # stock 0 in demo data
    with pytest.raises(orders.OrderError):
        await orders.create_order(session, c, [(b, 1)], orders.OrderDraft("V", "+998900000000", "pickup", "", "cash"), "telegram")


async def test_cart_quantity(session):
    c = await customers.get_or_create_telegram(session, 113, "Sardor", None)
    b = await book(session, "Alkimyogar")
    await orders.add_to_cart(session, c.id, b.id)
    await orders.add_to_cart(session, c.id, b.id)
    assert (await orders.get_cart(session, c.id))[0].quantity == 2
    await orders.change_cart_quantity(session, c.id, b.id, -2)
    assert await orders.get_cart(session, c.id) == []
