"""Telegram Mini App API: catalog (public), profile and orders (signed Telegram initData)."""

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.webapp import after_webapp_order
from app.core.config import settings
from app.core.webapp_auth import WebAppUser, require_webapp_user
from app.db.models import Book, Order
from app.db.session import get_session
from app.services import catalog, customers, notify, orders, payments, shop_settings

router = APIRouter(prefix="/api/webapp", tags=["webapp"])


def book_out(book: Book) -> dict[str, Any]:
    return {
        "id": book.id,
        "title": book.title,
        "author": book.author,
        "description": book.description,
        "price": book.price,
        "stock": book.stock,
        "in_stock": book.in_stock,
        "language": book.language,
        "pages": book.pages,
        "cover_type": book.cover_type,
        "image_url": book.image_url,
        "keywords": book.keywords,
        "category_id": book.category_id,
    }


def order_out(order: Order) -> dict[str, Any]:
    return {
        "id": order.id,
        "status": order.status,
        "status_label": orders.status_label(order.status, "uz"),
        "status_label_ru": orders.status_label(order.status, "ru"),
        "created_at": order.created_at.isoformat(),
        "delivery_type": order.delivery_type,
        "address": order.address,
        "payment_method": order.payment_method,
        "is_paid": order.is_paid,
        "items_total": order.items_total,
        "delivery_price": order.delivery_price,
        "total": order.total,
        "items": [{"book_id": i.book_id, "title": i.title, "price": i.price, "quantity": i.quantity} for i in order.items],
    }


@router.get("/catalog")
async def get_catalog(session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    """Everything the shop screen needs in one request: settings, categories and all active books."""
    cfg = await shop_settings.get_all(session)
    cats = await catalog.list_categories(session)
    books = await catalog.list_books(session)
    return {
        "shop": {
            "name": cfg["shop_name"],
            "about": cfg["about"],
            "delivery_price": shop_settings.as_int(cfg, "delivery_price"),
            "free_delivery_from": shop_settings.as_int(cfg, "free_delivery_from"),
            "delivery_info": cfg["delivery_info"],
            "pickup_address": cfg["pickup_address"],
            "working_hours": cfg["working_hours"],
            "contact_phone": cfg["contact_phone"],
            "contact_telegram": cfg["contact_telegram"],
            "cash_allowed": cfg["cash_on_delivery"] == "1",
            "auto_pay": settings.tolovapi_enabled,  # card payments confirmed by TolovAPI (no receipt photo)
        },
        "categories": [{"id": c.id, "name_uz": c.name_uz, "name_ru": c.name_ru or c.name_uz} for c in cats],
        "books": [book_out(b) for b in books],
    }


@router.get("/me")
async def get_me(
    user: WebAppUser = Depends(require_webapp_user), session: AsyncSession = Depends(get_session)
) -> dict[str, Any]:
    customer = await customers.get_or_create_telegram(session, user.id, user.full_name, user.username)
    saved = await orders.saved_addresses(session, customer.id)
    saved_post = await orders.saved_addresses(session, customer.id, "post", limit=1)
    last = saved[0].address if saved else ""
    recent = await orders.list_orders(session, customer_id=customer.id, limit=20)
    pays = await payments.latest_payments(session, [o.id for o in recent])
    out = []
    for o in recent:
        row = order_out(o)
        row["payment"] = payments.payment_out(pays.get(o.id))
        out.append(row)
    return {
        "full_name": customer.full_name or user.full_name,
        "phone": customer.phone or "",
        "address": orders.address_text(last),
        "location": orders.find_location(last),
        "addresses": [
            {"text": orders.address_text(o.address), "location": orders.find_location(o.address)}
            for o in saved
        ],
        "post_address": saved_post[0].address if saved_post else "",
        "language": customer.language or "uz",
        "orders": out,
    }


class OrderLineIn(BaseModel):
    book_id: int
    quantity: int = Field(ge=1, le=50)


class OrderIn(BaseModel):
    items: list[OrderLineIn] = Field(min_length=1, max_length=50)
    full_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(max_length=32)
    delivery_type: Literal["delivery", "post", "pickup"]
    address: str = Field(default="", max_length=500)
    payment_method: Literal["card", "cash"]
    note: str = Field(default="", max_length=500)
    # point picked on the map / "my location" (optional, both or neither)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


def _bad(detail: str) -> HTTPException:
    return HTTPException(422, detail)


@router.post("/orders", status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: OrderIn,
    user: WebAppUser = Depends(require_webapp_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    phone = orders.normalize_phone(payload.phone)
    if phone is None:
        raise _bad("Telefon raqam noto'g'ri")
    address = payload.address.strip()
    has_point = payload.latitude is not None and payload.longitude is not None
    if payload.delivery_type == "delivery" and len(address) < 5 and not has_point:
        raise _bad("Manzilni yozing yoki xaritada belgilang")
    if payload.delivery_type == "post" and len(address) < 5:
        raise _bad("Pochta uchun manzilni yozing: viloyat, tuman, ko'cha, uy")
    if payload.delivery_type == "delivery" and has_point:
        # same format as a Telegram location in the bot checkout; notify.py turns it into a map pin for admins
        link = orders.location_link(payload.latitude, payload.longitude)  # type: ignore[arg-type]
        address = f"{address}\n{link}" if address else link
    if payload.delivery_type == "delivery" and orders.outside_tashkent(address):
        raise _bad("Kuryer faqat Toshkent shahri ichida yetkazadi. Boshqa joylarga pochtani tanlang")
    cfg = await shop_settings.get_all(session)
    if payload.payment_method == "cash" and cfg["cash_on_delivery"] != "1":
        raise _bad("Naqd to'lov o'chirilgan")
    if payload.payment_method == "cash" and payload.delivery_type == "post":
        raise _bad("Pochta orqali yuborishda faqat karta bilan to'lanadi")

    quantities: dict[int, int] = {}
    for line in payload.items:  # merge duplicate lines; prices always come from the database
        quantities[line.book_id] = quantities.get(line.book_id, 0) + line.quantity
    books = await catalog.get_books(session, list(quantities))
    if len(books) != len(quantities):
        raise _bad("Ba'zi kitoblar sotuvda yo'q, savatni yangilang")

    customer = await customers.get_or_create_telegram(session, user.id, user.full_name, user.username)
    draft = orders.OrderDraft(
        full_name=payload.full_name.strip(),
        phone=phone,
        delivery_type=payload.delivery_type,
        address=address if payload.delivery_type != "pickup" else "",
        payment_method=payload.payment_method,
        note=payload.note.strip(),
    )
    try:
        order = await orders.create_order(session, customer, [(b, quantities[b.id]) for b in books], draft, "telegram")
    except orders.OrderError as exc:
        title = str(exc).split(":", 1)[1] if ":" in str(exc) else ""
        raise HTTPException(status.HTTP_409_CONFLICT, f"«{title}» yetarli emas" if title else "Buyurtma yaratilmadi") from exc

    await notify.notify_new_order(order)
    payment = await payments.start_payment(session, order) if order.payment_method == "card" else None
    await after_webapp_order(user.id, order, customer.language or "uz", cfg["card_number"], cfg["card_holder"], payment)
    result = order_out(order)
    result["payment"] = payments.payment_out(payment)
    if order.payment_method == "card" and payment is None:  # manual flow: show the shop card, receipt goes to the bot
        result["card"] = {"number": cfg["card_number"], "holder": cfg["card_holder"]}
    return result


@router.get("/orders/{order_id}")
async def get_order_status(
    order_id: int,
    user: WebAppUser = Depends(require_webapp_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """Polled by the success screen to show 'paid' as soon as TolovAPI confirms the transfer."""
    customer = await customers.get_or_create_telegram(session, user.id, user.full_name, user.username)
    order = await orders.get_order(session, order_id)
    if order is None or order.customer_id != customer.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Buyurtma topilmadi")
    result = order_out(order)
    result["payment"] = payments.payment_out(await payments.latest_payment(session, order.id))
    return result


@router.post("/orders/{order_id}/repay")
async def repay_order(
    order_id: int,
    user: WebAppUser = Depends(require_webapp_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """A fresh 5-minute TolovAPI reservation after the previous one expired."""
    customer = await customers.get_or_create_telegram(session, user.id, user.full_name, user.username)
    order = await orders.get_order(session, order_id)
    if order is None or order.customer_id != customer.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Buyurtma topilmadi")
    if order.is_paid:
        raise HTTPException(status.HTTP_409_CONFLICT, "Buyurtma allaqachon to'langan")
    payment = await payments.start_payment(session, order)
    if payment is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "To'lovni yaratib bo'lmadi, keyinroq urinib ko'ring")
    result = order_out(order)
    result["payment"] = payments.payment_out(payment)
    return result
