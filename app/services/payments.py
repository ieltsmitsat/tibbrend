"""Automatic card-payment confirmation via TolovAPI.

Flow: a card order gets a TolovAPI payment (exact amount + card, reserved 5 minutes) → the customer transfers
→ `poll_forever` asks TolovAPI every few seconds → on `paid` the order is marked paid and confirmed, and both
the customer and the admin group are told. Without TolovAPI settings everything falls back to manual receipts.
"""

import asyncio
import logging
from datetime import datetime

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.instance import bot
from app.bot.texts import t
from app.core.config import settings
from app.db.models import Order, Payment, utcnow
from app.db.session import SessionLocal
from app.services import courier, customer_notify, notify, orders
from app.services.catalog import money
from app.services.tolovapi import TolovApiClient, TolovApiError, tolovapi

logger = logging.getLogger(__name__)
MAX_AMOUNT_RETRIES = 5


def payment_text(payment: Payment, order: Order, lang: str) -> str:
    minutes = 5
    if payment.expires_at:
        minutes = max(1, round((payment.expires_at - utcnow()).total_seconds() / 60))
    diff = ""
    if payment.amount > order.total:
        diff = t("pay_exact_note", lang, extra=money(payment.amount - order.total))
    return t("pay_auto", lang, amount=money(payment.amount), card=payment.card_number, minutes=minutes, diff=diff)


def repay_kb(order_id: int, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t("btn_repay", lang), callback_data=f"repay:{order_id}")]])


async def latest_payments(session: AsyncSession, order_ids: list[int]) -> dict[int, Payment]:
    """The newest payment of each order, in one query."""
    if not order_ids:
        return {}
    rows = (await session.execute(select(Payment).where(Payment.order_id.in_(order_ids)).order_by(Payment.id))).scalars()
    return {p.order_id: p for p in rows}  # later ids overwrite earlier ones


async def latest_payment(session: AsyncSession, order_id: int) -> Payment | None:
    stmt = select(Payment).where(Payment.order_id == order_id).order_by(Payment.id.desc()).limit(1)
    return (await session.execute(stmt)).scalar_one_or_none()


async def start_payment(session: AsyncSession, order: Order, client: TolovApiClient | None = None) -> Payment | None:
    """Create a TolovAPI payment for an unpaid card order. None = not configured or failed (use manual receipts)."""
    client = client or tolovapi
    if not settings.tolovapi_enabled or order.payment_method != "card" or order.is_paid or order.status == "cancelled":
        return None
    # one live payment per order: release an older reservation first
    for old in (await session.execute(select(Payment).where(Payment.order_id == order.id, Payment.status == "pending"))).scalars():
        try:
            await client.cancel(old.payment_id)
        except TolovApiError as exc:
            logger.info("Cancel of old payment %s failed: %s", old.payment_id, exc)
        old.status = "cancel"

    amount = order.total
    for _ in range(MAX_AMOUNT_RETRIES):
        try:
            created = await client.create(amount, str(order.id))
            break
        except TolovApiError as exc:
            suggested = exc.data.get("suggested_amount")
            if exc.code == "amount_busy" and suggested:
                amount = int(suggested)
                continue
            logger.warning("TolovAPI create failed for order #%s: %s (%s)", order.id, exc, exc.code)
            await session.commit()
            return None
    else:
        await session.commit()
        return None

    payment = Payment(
        order_id=order.id,
        payment_id=created.payment_id,
        amount=created.amount,
        card_number=created.card_number,
        expires_at=created.expires_at,
    )
    session.add(payment)
    await session.commit()
    return payment


async def release_for_order(session: AsyncSession, order_id: int, client: TolovApiClient | None = None) -> None:
    """Order cancelled: free its pending TolovAPI reservation so the amount is not waited for any more."""
    client = client or tolovapi
    pending = list((await session.execute(select(Payment).where(Payment.order_id == order_id, Payment.status == "pending"))).scalars())
    for payment in pending:
        if settings.tolovapi_enabled:
            try:
                await client.cancel(payment.payment_id)
            except TolovApiError as exc:
                logger.info("Cancel of payment %s failed: %s", payment.payment_id, exc)
        payment.status = "cancel"
    if pending:
        await session.commit()


async def _mark_paid(session: AsyncSession, payment: Payment, is_test: bool) -> None:
    payment.status = "paid"
    payment.is_test = is_test
    order = await orders.get_order(session, payment.order_id)
    if order is None:
        await session.commit()
        return
    if order.status == "cancelled":
        # money arrived after the order was cancelled: never confirm it, ask a human to refund
        await session.commit()
        await notify.send_to_admins(
            f"⚠️ Bekor qilingan buyurtma #{order.id} uchun to'lov tushdi: {money(payment.amount)}\n"
            f"👤 {order.full_name}, {order.phone}\nPulni qaytaring yoki buyurtmani qayta tiklang."
        )
        return
    if is_test and settings.is_production:
        # TolovAPI's "Sinov to'lovi" button: never fulfil an order from a test payment in production
        await session.commit()
        await notify.send_to_admins(f"🧪 Sinov to'lovi keldi (#{order.id}, {money(payment.amount)}); buyurtma tasdiqlanmadi.")
        return
    order.is_paid = True
    newly_confirmed = order.status == "new"
    if newly_confirmed:
        order.status = "confirmed"
    await session.commit()
    lang = order.customer.language or "uz"
    await customer_notify.send_text(order.customer, t("pay_paid", lang, id=order.id))
    test_mark = " 🧪 (sinov)" if is_test else ""
    await notify.send_to_admins(
        f"💰 To'lov tushdi{test_mark}: #{order.id} — {money(payment.amount)}\n"
        f"👤 {order.full_name}, {order.phone}\n✅ Buyurtma avtomatik tasdiqlandi (TolovAPI)",
        notify.order_admin_keyboard(order.id),
    )
    if newly_confirmed:
        await courier.order_status_changed(session, order)


async def mark_paid_manually(session: AsyncSession, order_id: int, client: TolovApiClient | None = None) -> Order:
    """Admin confirms the money arrived (receipt checked, cash collected). Releases any pending TolovAPI reservation,
    so the customer is not asked to pay again and the reserved amount is freed for other customers."""
    client = client or tolovapi
    order = await orders.get_order(session, order_id)
    if order is None:
        raise orders.OrderError("not_found")
    if order.status == "cancelled":
        raise orders.OrderError("cancelled")
    if order.is_paid:
        return order
    pending = (await session.execute(select(Payment).where(Payment.order_id == order.id, Payment.status == "pending"))).scalars()
    for payment in pending:
        try:
            await client.cancel(payment.payment_id)
        except TolovApiError as exc:
            logger.info("Cancel of payment %s failed: %s", payment.payment_id, exc)
        payment.status = "cancel"
    order.is_paid = True
    newly_confirmed = order.status == "new"
    if newly_confirmed:
        order.status = "confirmed"
    await session.commit()
    lang = order.customer.language or "uz"
    await customer_notify.send_text(order.customer, t("pay_paid", lang, id=order.id))
    if newly_confirmed:
        await courier.order_status_changed(session, order)
    return order


async def _mark_cancelled(session: AsyncSession, payment: Payment) -> None:
    payment.status = "cancel"
    await session.commit()
    order = await orders.get_order(session, payment.order_id)
    if order is None or order.is_paid or order.status == "cancelled":
        return
    if await latest_payment(session, order.id) is not payment:
        return  # a newer payment replaced this one; nothing to tell the customer
    lang = order.customer.language or "uz"
    if order.customer.platform == "instagram":
        await customer_notify.send_text(order.customer, t("pay_expired_ig", lang, id=order.id))
    elif order.customer.telegram_id and settings.BOT_TOKEN:
        try:
            await bot.send_message(order.customer.telegram_id, t("pay_expired", lang, id=order.id), reply_markup=repay_kb(order.id, lang))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not tell customer about expired payment #%s: %s", order.id, exc)
    # the books stay reserved for this order: let a human decide to wait, call or cancel
    await notify.send_to_admins(
        f"⌛ #{order.id}: to'lov 5 daqiqada kelmadi ({money(payment.amount)}).\n"
        f"👤 {order.full_name}, {order.phone}\nMijozga qayta to'lash taklif qilindi. Kerak bo'lsa bekor qiling.",
        notify.order_admin_keyboard(order.id),
    )


async def poll_once(client: TolovApiClient | None = None) -> None:
    client = client or tolovapi
    async with SessionLocal() as session:
        pending = list((await session.execute(select(Payment).where(Payment.status == "pending"))).scalars())
        for payment in pending:
            try:
                st = await client.status(payment.payment_id)
            except TolovApiError as exc:
                logger.info("TolovAPI status failed for %s: %s", payment.payment_id, exc)
                # give up on a payment we cannot read long after its reservation ended
                if payment.expires_at and (utcnow() - payment.expires_at).total_seconds() > 3600:
                    payment.status = "cancel"
                    await session.commit()
                continue
            if st.status == "paid":
                await _mark_paid(session, payment, st.test)
            elif st.status == "cancel":
                await _mark_cancelled(session, payment)


async def poll_forever() -> None:
    if not settings.tolovapi_enabled:
        logger.info("TolovAPI is not configured: card payments use manual receipts.")
        return
    logger.info("TolovAPI payment checker started (every %ss).", settings.TOLOVAPI_POLL_SECONDS)
    while True:
        try:
            await poll_once()
        except Exception:  # noqa: BLE001 - never let the checker die
            logger.exception("TolovAPI poll failed")
        await asyncio.sleep(settings.TOLOVAPI_POLL_SECONDS)


def payment_out(payment: Payment | None) -> dict[str, object] | None:
    if payment is None:
        return None
    expires: datetime | None = payment.expires_at
    return {
        "status": payment.status,
        "amount": payment.amount,
        "card_number": payment.card_number,
        "expires_at": expires.isoformat() + "Z" if expires else None,
    }
