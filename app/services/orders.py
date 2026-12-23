"""Cart and order logic shared by Telegram, Instagram and the admin panel."""

import re
from dataclasses import dataclass

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import ORDER_STATUSES, Book, CartItem, Customer, Order, OrderItem
from app.services import shop_settings


class OrderError(Exception):
    """Raised when an order cannot be created (e.g. a book is out of stock)."""


PHONE_RE = re.compile(r"^\+?\d{9,15}$")


LOCATION_RE = re.compile(r"maps\.google\.com/\?q=(-?\d{1,2}(?:\.\d+)?),(-?\d{1,3}(?:\.\d+)?)")
LOCATION_LINE_RE = re.compile(r"\s*📍?\s*https://maps\.google\.com/\?q=\S+\s*")


def location_link(latitude: float, longitude: float) -> str:
    return f"📍 https://maps.google.com/?q={latitude:.6f},{longitude:.6f}"


def find_location(address: str) -> tuple[float, float] | None:
    """Coordinates stored in an order address as a map link (bot location or Mini App map)."""
    m = LOCATION_RE.search(address or "")
    if not m:
        return None
    lat, lon = float(m.group(1)), float(m.group(2))
    return (lat, lon) if -90 <= lat <= 90 and -180 <= lon <= 180 else None


def outside_tashkent(address: str) -> bool:
    """True when the address has a map point the courier does not serve. Typed addresses cannot be checked."""
    point = find_location(address)
    # shortcut: a rectangle around the city, so nearby suburbs pass; use the real border if that causes trouble
    return point is not None and not (41.13 <= point[0] <= 41.44 and 69.08 <= point[1] <= 69.55)


def address_text(address: str) -> str:
    """The typed part of an order address, without the map link."""
    return LOCATION_LINE_RE.sub("", address or "").strip()


def normalize_phone(raw: str) -> str | None:
    """'90 123 45 67' -> '+998901234567'; None if it does not look like a phone number."""
    digits = re.sub(r"[\s()\-]", "", raw)
    if not PHONE_RE.match(digits):
        return None
    if len(digits) == 9 and not digits.startswith("+"):
        digits = "+998" + digits
    elif not digits.startswith("+"):
        digits = "+" + digits
    return digits


# --- Cart -----------------------------------------------------------------------------


async def get_cart(session: AsyncSession, customer_id: int) -> list[CartItem]:
    stmt = (
        select(CartItem)
        .options(selectinload(CartItem.book))
        .where(CartItem.customer_id == customer_id)
        .order_by(CartItem.id)
    )
    return list((await session.execute(stmt)).scalars().all())


async def add_to_cart(session: AsyncSession, customer_id: int, book_id: int, quantity: int = 1) -> None:
    stmt = select(CartItem).where(CartItem.customer_id == customer_id, CartItem.book_id == book_id)
    item = (await session.execute(stmt)).scalar_one_or_none()
    if item is None:
        session.add(CartItem(customer_id=customer_id, book_id=book_id, quantity=quantity))
    else:
        item.quantity += quantity
    await session.commit()


async def change_cart_quantity(session: AsyncSession, customer_id: int, book_id: int, delta: int) -> None:
    stmt = select(CartItem).where(CartItem.customer_id == customer_id, CartItem.book_id == book_id)
    item = (await session.execute(stmt)).scalar_one_or_none()
    if item is None:
        return
    item.quantity += delta
    if item.quantity <= 0:
        await session.delete(item)
    await session.commit()


async def clear_cart(session: AsyncSession, customer_id: int) -> None:
    await session.execute(delete(CartItem).where(CartItem.customer_id == customer_id))
    await session.commit()


# --- Orders ---------------------------------------------------------------------------


@dataclass
class OrderDraft:
    full_name: str
    phone: str
    delivery_type: str  # delivery | post | pickup
    address: str
    payment_method: str  # card | cash
    note: str = ""


async def calc_delivery(session: AsyncSession, items_total: int, delivery_type: str) -> int:
    if delivery_type == "pickup":
        return 0
    cfg = await shop_settings.get_all(session)
    free_from = shop_settings.as_int(cfg, "free_delivery_from")
    if free_from and items_total >= free_from:
        return 0
    return shop_settings.as_int(cfg, "delivery_price")


async def create_order(
    session: AsyncSession,
    customer: Customer,
    lines: list[tuple[Book, int]],
    draft: OrderDraft,
    channel: str,
) -> Order:
    """Create an order, reserve stock and remember the customer's contact details."""
    if not lines:
        raise OrderError("empty")
    for book, qty in lines:  # quick answer from what was loaded; the real check is the reservation below
        if not book.is_active or book.stock < qty:
            raise OrderError(f"out_of_stock:{book.title}")

    # Reserve stock first, each book with one conditional UPDATE: the database checks and decrements in a
    # single step, so two customers can never both take the last copy (a read-then-write would let them).
    reserved: list[tuple[int, int]] = []
    for book, qty in lines:
        title = book.title
        if not await _take_stock(session, book.id, qty):
            for book_id, taken in reserved:  # undo this order's earlier lines, nothing stays half-reserved
                await _return_stock(session, book_id, taken)
            await session.commit()
            raise OrderError(f"out_of_stock:{title}")
        reserved.append((book.id, qty))

    items_total = sum(book.price * qty for book, qty in lines)
    delivery_price = await calc_delivery(session, items_total, draft.delivery_type)
    order = Order(
        customer_id=customer.id,
        channel=channel,
        full_name=draft.full_name,
        phone=draft.phone,
        delivery_type=draft.delivery_type,
        address=draft.address,
        payment_method=draft.payment_method,
        note=draft.note,
        items_total=items_total,
        delivery_price=delivery_price,
        total=items_total + delivery_price,
    )
    for book, qty in lines:
        order.items.append(OrderItem(book_id=book.id, title=book.title, price=book.price, quantity=qty))
    customer.full_name = draft.full_name or customer.full_name
    customer.phone = draft.phone or customer.phone
    if draft.address:
        customer.address = draft.address
    session.add(order)
    await session.commit()
    for book, _ in lines:  # the UPDATE ran in the database: load the new stock into the objects callers hold
        await session.refresh(book, ["stock"])
    return await get_order(session, order.id)  # type: ignore[return-value]


async def _take_stock(session: AsyncSession, book_id: int, qty: int) -> bool:
    """Decrement stock only if enough is left. False when another order took it first."""
    result = await session.execute(
        update(Book)
        .where(Book.id == book_id, Book.is_active.is_(True), Book.stock >= qty)
        .values(stock=Book.stock - qty)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1  # type: ignore[attr-defined]


async def _return_stock(session: AsyncSession, book_id: int, qty: int) -> None:
    await session.execute(
        update(Book).where(Book.id == book_id).values(stock=Book.stock + qty).execution_options(synchronize_session=False)
    )


async def get_order(session: AsyncSession, order_id: int) -> Order | None:
    stmt = (
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.customer))
        .where(Order.id == order_id)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def list_orders(
    session: AsyncSession, status: str | None = None, customer_id: int | None = None, limit: int = 200, offset: int = 0
) -> list[Order]:
    stmt = (
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.customer))
        .order_by(Order.id.desc())
        .limit(limit)
        .offset(offset)
    )
    if status:
        stmt = stmt.where(Order.status == status)
    if customer_id is not None:
        stmt = stmt.where(Order.customer_id == customer_id)
    return list((await session.execute(stmt)).scalars().all())


async def saved_addresses(
    session: AsyncSession, customer_id: int, delivery_type: str = "delivery", limit: int = 5
) -> list[Order]:
    """The customer's different addresses for this delivery type, newest first: one order stands for each address."""
    found: dict[tuple[object, ...], Order] = {}
    # shortcut: looks at the last 50 orders only, add an addresses table when customers need to name or delete them
    for order in await list_orders(session, customer_id=customer_id, limit=50):
        if order.delivery_type != delivery_type or not order.address:
            continue
        point = find_location(order.address)
        # ~100 m rounding: GPS gives a slightly different point for the same house every time
        key = (address_text(order.address).casefold(), *(round(c, 3) for c in point or ()))
        found.setdefault(key, order)
    return list(found.values())[:limit]


async def set_status(session: AsyncSession, order_id: int, status: str) -> Order:
    if status not in ORDER_STATUSES:
        raise OrderError(f"bad_status:{status}")
    order = await get_order(session, order_id)
    if order is None:
        raise OrderError("not_found")
    was_cancelled = order.status == "cancelled"
    if status == "cancelled" and not was_cancelled:
        # return reserved stock (in the database, so a parallel order cannot overwrite it)
        for item in order.items:
            if item.book_id:
                await _return_stock(session, item.book_id, item.quantity)
    elif was_cancelled and status != "cancelled":
        # restoring a cancelled order: its books went back to stock, so reserve them again (all or nothing)
        taken: list[tuple[int, int]] = []
        for item in order.items:
            if not item.book_id:
                continue
            if not await _take_stock(session, item.book_id, item.quantity):
                for book_id, qty in taken:  # give back what this restore already took (like create_order)
                    await _return_stock(session, book_id, qty)
                await session.commit()  # commit, not rollback: objects stay usable (expire_on_commit=False)
                raise OrderError(f"out_of_stock:{item.title}")
            taken.append((item.book_id, item.quantity))
    order.status = status
    if status in ("new", "confirmed"):  # back in the shop: any courier may take it again
        order.courier_id = None
    # Status and payment are separate: confirming or shipping a card order does NOT mean the money arrived.
    # Card orders become paid only via TolovAPI or an explicit "payment received" action (payments.mark_paid_manually).
    # Cash is collected by the courier, so a delivered cash order is paid.
    if status == "delivered" and order.payment_method == "cash":
        order.is_paid = True
    await session.commit()
    if status == "cancelled" and not was_cancelled:
        from app.services import payments  # local import: payments depends on this module

        await payments.release_for_order(session, order.id)
    return order


STATUS_LABELS = {
    "uz": {
        "new": "🆕 Yangi",
        "confirmed": "✅ Tasdiqlandi",
        "shipped": "🚚 Yo'lda",
        "delivered": "📦 Yetkazildi",
        "cancelled": "❌ Bekor qilindi",
    },
    "ru": {
        "new": "🆕 Новый",
        "confirmed": "✅ Подтверждён",
        "shipped": "🚚 В пути",
        "delivered": "📦 Доставлен",
        "cancelled": "❌ Отменён",
    },
}


def status_label(status: str, lang: str = "uz") -> str:
    return STATUS_LABELS.get(lang, STATUS_LABELS["uz"]).get(status, status)


def delivery_label(delivery_type: str, lang: str = "uz") -> str:
    if delivery_type == "post":
        return "📮 Почта (BTS, UzPost)" if lang == "ru" else "📮 Pochta (BTS, UzPost)"
    return "🚚 Доставка курьером" if lang == "ru" else "🚚 Kuryer orqali yetkazish"


def order_summary(order: Order, lang: str = "uz") -> str:
    from app.services.catalog import money

    uz = lang != "ru"
    lines = [f"🧾 {'Buyurtma' if uz else 'Заказ'} #{order.id} — {status_label(order.status, lang)}"]
    for it in order.items:
        lines.append(f"• {it.title} × {it.quantity} = {money(it.price * it.quantity)}")
    if order.delivery_type != "pickup":
        lines.append(f"{delivery_label(order.delivery_type, lang)}: {money(order.delivery_price) if order.delivery_price else ('bepul' if uz else 'бесплатно')}")
        if order.address:
            lines.append(f"📍 {order.address}")
    else:
        lines.append(f"🏬 {'Olib ketish' if uz else 'Самовывоз'}")
    pay = {"card": "💳 Karta" if uz else "💳 Карта", "cash": "💵 Naqd" if uz else "💵 Наличные"}
    lines.append(f"{pay.get(order.payment_method, order.payment_method)}{' ✔️' if order.is_paid else ''}")
    lines.append(f"💰 {'Jami' if uz else 'Итого'}: {money(order.total)}")
    return "\n".join(lines)
