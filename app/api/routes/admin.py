"""Admin panel API (all endpoints require a login token)."""

from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_admin
from app.db.models import Book, Category, ChatMessage, Customer, Order, Payment, utcnow
from app.db.session import get_session
from app.services import catalog, courier, customer_notify, customers, orders, payments, shop_settings
from app.services.state import state

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])
DB = Depends(get_session)


# --- schemas -------------------------------------------------------------------------


class CategoryIn(BaseModel):
    name_uz: str = Field(min_length=1, max_length=255)
    name_ru: str = ""
    sort_order: int = 0
    is_active: bool = True


class BookIn(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    author: str = ""
    description: str = ""
    price: int = Field(ge=0)
    stock: int = Field(ge=0, default=0)
    language: str = "o'zbek"
    pages: int | None = None
    cover_type: str = ""
    image_url: str = ""
    keywords: str = ""
    category_id: int | None = None
    is_active: bool = True


class StatusIn(BaseModel):
    status: str


class SendIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class PauseIn(BaseModel):
    paused: bool
    minutes: int = 30


def book_out(b: Book) -> dict[str, Any]:
    return {
        "id": b.id, "title": b.title, "author": b.author, "description": b.description, "price": b.price,
        "stock": b.stock, "language": b.language, "pages": b.pages, "cover_type": b.cover_type,
        "image_url": b.image_url, "keywords": b.keywords, "category_id": b.category_id,
        "category": b.category.name_uz if b.category else None, "is_active": b.is_active,
    }


def customer_out(c: Customer | None) -> dict[str, Any] | None:
    if c is None:
        return None
    return {
        "id": c.id, "platform": c.platform, "telegram_id": c.telegram_id, "instagram_id": c.instagram_id,
        "username": c.username, "full_name": c.full_name, "phone": c.phone, "language": c.language,
    }


def order_out(o: Order, payment: Payment | None = None) -> dict[str, Any]:
    """Everything stored for an order, so the panel shows exactly what the bot / Mini App received."""
    point = orders.find_location(o.address) if o.delivery_type != "pickup" else None
    return {
        "id": o.id, "status": o.status, "status_label": orders.status_label(o.status), "channel": o.channel,
        "full_name": o.full_name, "phone": o.phone,
        "delivery_type": o.delivery_type, "address": o.address,
        "address_text": orders.LOCATION_LINE_RE.sub("\n", o.address or "").strip(),
        "location": {"lat": point[0], "lon": point[1]} if point else None,
        "payment_method": o.payment_method,
        "is_paid": o.is_paid, "has_receipt": bool(o.receipt_file_id), "receipt": o.receipt_file_id
        if o.receipt_file_id and o.receipt_file_id.startswith("http") else None,
        "payment": payments.payment_out(payment),
        "items_total": o.items_total, "delivery_price": o.delivery_price, "total": o.total, "note": o.note,
        "created_at": o.created_at.isoformat(), "updated_at": o.updated_at.isoformat() if o.updated_at else None,
        "customer_id": o.customer_id, "customer": customer_out(o.customer),
        "items": [
            {"book_id": i.book_id, "title": i.title, "price": i.price, "quantity": i.quantity, "sum": i.price * i.quantity}
            for i in o.items
        ],
    }


def chat_key(c: Customer) -> str:
    return f"ig:{c.instagram_id}" if c.platform == "instagram" else f"tg:{c.telegram_id}"


# --- dashboard -----------------------------------------------------------------------


@router.get("/stats")
async def stats(session: AsyncSession = DB) -> dict[str, Any]:
    since = utcnow() - timedelta(days=30)
    by_status = dict(
        (await session.execute(select(Order.status, func.count()).group_by(Order.status))).all()
    )
    revenue = (
        await session.execute(
            select(func.coalesce(func.sum(Order.total), 0)).where(
                Order.status.in_(["confirmed", "shipped", "delivered"]), Order.created_at >= since
            )
        )
    ).scalar()
    return {
        "orders_by_status": by_status,
        "revenue_30d": int(revenue or 0),
        "customers": (await session.execute(select(func.count(Customer.id)))).scalar(),
        "books": (await session.execute(select(func.count(Book.id)))).scalar(),
        "messages_30d": (
            await session.execute(select(func.count(ChatMessage.id)).where(ChatMessage.created_at >= since))
        ).scalar(),
        "low_stock": [
            {"id": b.id, "title": b.title, "stock": b.stock}
            for b in (
                await session.execute(
                    select(Book).where(Book.is_active.is_(True), Book.stock <= 2).order_by(Book.stock).limit(10)
                )
            ).scalars()
        ],
    }


# --- categories ----------------------------------------------------------------------


@router.get("/categories")
async def list_categories(session: AsyncSession = DB) -> list[dict[str, Any]]:
    rows = (await session.execute(select(Category).order_by(Category.sort_order, Category.id))).scalars()
    return [
        {"id": c.id, "name_uz": c.name_uz, "name_ru": c.name_ru, "sort_order": c.sort_order, "is_active": c.is_active}
        for c in rows
    ]


@router.post("/categories", status_code=201)
async def create_category(data: CategoryIn, session: AsyncSession = DB) -> dict[str, int]:
    cat = Category(**data.model_dump())
    session.add(cat)
    await session.commit()
    return {"id": cat.id}


@router.put("/categories/{cat_id}")
async def update_category(cat_id: int, data: CategoryIn, session: AsyncSession = DB) -> dict[str, bool]:
    cat = await session.get(Category, cat_id)
    if cat is None:
        raise HTTPException(404)
    for k, v in data.model_dump().items():
        setattr(cat, k, v)
    await session.commit()
    return {"ok": True}


@router.delete("/categories/{cat_id}")
async def delete_category(cat_id: int, session: AsyncSession = DB) -> dict[str, bool]:
    cat = await session.get(Category, cat_id)
    if cat is None:
        raise HTTPException(404)
    for book in (await session.execute(select(Book).where(Book.category_id == cat_id))).scalars():
        book.category_id = None
    await session.delete(cat)
    await session.commit()
    return {"ok": True}


# --- books ---------------------------------------------------------------------------


@router.get("/books")
async def list_books(session: AsyncSession = DB) -> list[dict[str, Any]]:
    return [book_out(b) for b in await catalog.list_books(session, only_active=False)]


@router.post("/books", status_code=201)
async def create_book(data: BookIn, session: AsyncSession = DB) -> dict[str, int]:
    book = Book(**data.model_dump())
    session.add(book)
    await session.commit()
    return {"id": book.id}


@router.put("/books/{book_id}")
async def update_book(book_id: int, data: BookIn, session: AsyncSession = DB) -> dict[str, bool]:
    book = await session.get(Book, book_id)
    if book is None:
        raise HTTPException(404)
    for k, v in data.model_dump().items():
        setattr(book, k, v)
    await session.commit()
    return {"ok": True}


@router.delete("/books/{book_id}")
async def delete_book(book_id: int, session: AsyncSession = DB) -> dict[str, bool]:
    """Books are hidden rather than deleted, so old orders keep their history."""
    book = await session.get(Book, book_id)
    if book is None:
        raise HTTPException(404)
    book.is_active = False
    await session.commit()
    return {"ok": True}


# --- orders --------------------------------------------------------------------------


async def latest_payments(session: AsyncSession, order_ids: list[int]) -> dict[int, Payment]:
    """The newest TolovAPI payment of each order, in one query."""
    if not order_ids:
        return {}
    rows = (
        await session.execute(select(Payment).where(Payment.order_id.in_(order_ids)).order_by(Payment.id))
    ).scalars()
    return {p.order_id: p for p in rows}  # later ids overwrite earlier ones


@router.get("/orders")
async def list_orders(
    response: Response,
    status_filter: str | None = None,
    limit: int = Query(default=500, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = DB,
) -> list[dict[str, Any]]:
    """Newest first. X-Total-Count tells the panel how many orders match, so none are silently cut off."""
    status_value = status_filter or None
    total_stmt = select(func.count(Order.id))
    if status_value:
        total_stmt = total_stmt.where(Order.status == status_value)
    response.headers["X-Total-Count"] = str((await session.execute(total_stmt)).scalar() or 0)
    rows = await orders.list_orders(session, status=status_value, limit=limit, offset=offset)
    pays = await latest_payments(session, [o.id for o in rows])
    return [order_out(o, pays.get(o.id)) for o in rows]


@router.get("/orders/{order_id}")
async def get_order(order_id: int, session: AsyncSession = DB) -> dict[str, Any]:
    order = await orders.get_order(session, order_id)
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Buyurtma topilmadi")
    return order_out(order, await payments.latest_payment(session, order.id))


@router.post("/orders/{order_id}/status")
async def change_order_status(order_id: int, data: StatusIn, session: AsyncSession = DB) -> dict[str, Any]:
    try:
        order = await orders.set_status(session, order_id, data.status)
    except orders.OrderError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    await customer_notify.order_status_changed(order)
    await courier.order_status_changed(session, order)
    await session.refresh(order, ["updated_at"])
    return order_out(order, await payments.latest_payment(session, order.id))


@router.post("/orders/{order_id}/paid")
async def mark_order_paid(order_id: int, session: AsyncSession = DB) -> dict[str, Any]:
    """Admin confirms the money arrived. Separate from the status: confirming an order does not mark it paid."""
    try:
        order = await payments.mark_paid_manually(session, order_id)
    except orders.OrderError as exc:
        code = status.HTTP_404_NOT_FOUND if str(exc) == "not_found" else status.HTTP_400_BAD_REQUEST
        raise HTTPException(code, str(exc)) from exc
    await session.refresh(order, ["updated_at"])
    return order_out(order, await payments.latest_payment(session, order.id))


# --- chats ---------------------------------------------------------------------------


@router.get("/chats")
async def list_chats(session: AsyncSession = DB) -> list[dict[str, Any]]:
    stmt = select(Customer).where(Customer.last_message_at.is_not(None)).order_by(Customer.last_message_at.desc()).limit(100)
    result = []
    for c in (await session.execute(stmt)).scalars():
        last = (
            await session.execute(
                select(ChatMessage).where(ChatMessage.customer_id == c.id).order_by(ChatMessage.id.desc()).limit(1)
            )
        ).scalar_one_or_none()
        result.append(
            {
                "customer_id": c.id, "platform": c.platform, "name": c.full_name or c.username or "",
                "username": c.username, "phone": c.phone, "last_text": last.text[:120] if last else "",
                "last_at": c.last_message_at.isoformat() if c.last_message_at else None,
                "ai_paused": await state.is_ai_paused(chat_key(c)),
            }
        )
    return result


@router.get("/chats/{customer_id}")
async def chat_messages(customer_id: int, session: AsyncSession = DB) -> dict[str, Any]:
    customer = await session.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(404)
    msgs = await customers.history(session, customer_id, limit=200)
    return {
        "customer": {
            "id": customer.id, "platform": customer.platform, "name": customer.full_name or customer.username,
            "phone": customer.phone, "address": customer.address, "ai_paused": await state.is_ai_paused(chat_key(customer)),
        },
        "messages": [{"role": m.role, "text": m.text, "at": m.created_at.isoformat()} for m in msgs],
    }


@router.post("/chats/{customer_id}/send")
async def send_message(customer_id: int, data: SendIn, session: AsyncSession = DB) -> dict[str, bool]:
    """Operator replies manually; AI pauses for this chat so it does not interrupt."""
    customer = await session.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(404)
    if not await customer_notify.send_text(customer, data.text):
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Xabar yuborilmadi")
    await customers.log_message(session, customer, "operator", data.text, customer.platform)
    await state.pause_ai(chat_key(customer))
    return {"ok": True}


@router.post("/chats/{customer_id}/pause")
async def pause_chat(customer_id: int, data: PauseIn, session: AsyncSession = DB) -> dict[str, bool]:
    customer = await session.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(404)
    if data.paused:
        await state.pause_ai(chat_key(customer), max(1, data.minutes) * 60)
    else:
        await state.resume_ai(chat_key(customer))
    return {"paused": data.paused}


# --- settings ------------------------------------------------------------------------


@router.get("/settings")
async def get_settings(session: AsyncSession = DB) -> dict[str, str]:
    return await shop_settings.get_all(session)


@router.put("/settings")
async def put_settings(data: dict[str, str], session: AsyncSession = DB) -> dict[str, str]:
    return await shop_settings.update(session, data)
