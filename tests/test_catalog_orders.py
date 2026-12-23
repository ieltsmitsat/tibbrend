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


async def test_last_copy_cannot_be_sold_twice_at_the_same_time():
    """Two customers press "order" together for the last copy: exactly one order, stock never below zero."""
    import asyncio

    from app.db.models import Customer, Order
    from app.db.session import SessionLocal

    async with SessionLocal() as s:
        b = Book(title="Oxirgi nusxa", price=10000, stock=1)
        c1, c2 = Customer(platform="telegram", telegram_id=901), Customer(platform="telegram", telegram_id=902)
        s.add_all([b, c1, c2])
        await s.commit()
        book_id, ids = b.id, (c1.id, c2.id)

    async def buy(customer_id):
        async with SessionLocal() as s:
            bk, cust = await s.get(Book, book_id), await s.get(Customer, customer_id)
            await asyncio.sleep(0)  # both have read stock=1 before either orders
            draft = orders.OrderDraft("A", "+998901234567", "pickup", "", "cash")
            try:
                await orders.create_order(s, cust, [(bk, 1)], draft, "telegram")
                return "ok"
            except orders.OrderError:
                return "refused"

    assert sorted(await asyncio.gather(buy(ids[0]), buy(ids[1]))) == ["ok", "refused"]
    async with SessionLocal() as s:
        assert (await s.get(Book, book_id)).stock == 0
        assert len((await s.execute(select(Order))).scalars().all()) == 1


async def test_failed_multi_book_order_reserves_nothing(session):
    c = await customers.get_or_create_telegram(session, 114, "Ali", None)
    ok, sold_out = await book(session, "Atom odatlar"), await book(session, "Alkimyogar")
    before = ok.stock
    from sqlalchemy import update

    from app.db.session import SessionLocal

    async with SessionLocal() as other:  # another order takes the last copies after this one loaded the books
        await other.execute(update(Book).where(Book.id == sold_out.id).values(stock=0))
        await other.commit()
    assert sold_out.stock > 0  # what this request still believes
    with pytest.raises(orders.OrderError):
        await orders.create_order(session, c, [(ok, 1), (sold_out, 1)], orders.OrderDraft("A", "+998901234567", "pickup", "", "cash"), "telegram")
    await session.refresh(ok)
    assert ok.stock == before  # the first line's reservation was given back


async def test_restoring_cancelled_order_reserves_stock_and_stays_unpaid(session):
    c = await customers.get_or_create_telegram(session, 114, "Ali", "ali")
    b = await book(session, "Atom odatlar")  # 20 in stock
    order = await orders.create_order(session, c, [(b, 2)], orders.OrderDraft("Ali", "+998901112233", "pickup", "", "card"), "telegram")
    await orders.set_status(session, order.id, "cancelled")
    await session.refresh(b)
    assert b.stock == 20
    restored = await orders.set_status(session, order.id, "confirmed")
    await session.refresh(b)
    assert b.stock == 18  # taken again, not left at 20
    assert restored.status == "confirmed" and restored.is_paid is False  # no payment happened
    await orders.set_status(session, order.id, "shipped")  # moving between active statuses keeps stock as is
    await session.refresh(b)
    assert b.stock == 18


async def test_restoring_cancelled_order_fails_when_stock_is_gone(session):
    c = await customers.get_or_create_telegram(session, 115, "Vali", None)
    b = await book(session, "Boy ota, kambag'al ota")  # 5 in stock
    draft = orders.OrderDraft("Vali", "+998901112233", "pickup", "", "cash")
    first = await orders.create_order(session, c, [(b, 3)], draft, "telegram")
    await orders.set_status(session, first.id, "cancelled")
    await session.refresh(b)
    await orders.create_order(session, c, [(b, 4)], draft, "telegram")  # someone else buys them meanwhile
    with pytest.raises(orders.OrderError, match="out_of_stock"):
        await orders.set_status(session, first.id, "confirmed")
    again = await orders.get_order(session, first.id)
    await session.refresh(b)
    assert again.status == "cancelled" and b.stock == 1  # nothing half-changed


async def test_receipt_alone_does_not_mark_card_order_paid(session):
    c = await customers.get_or_create_telegram(session, 116, "Sardor", None)
    b = await book(session, "Alkimyogar")
    order = await orders.create_order(session, c, [(b, 1)], orders.OrderDraft("S", "+998901112233", "pickup", "", "card"), "telegram")
    order.receipt_file_id = "photo123"
    await session.commit()
    assert (await orders.set_status(session, order.id, "confirmed")).is_paid is False  # an admin checks the money first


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
