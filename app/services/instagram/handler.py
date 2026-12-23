"""Process Instagram webhook events: DMs → AI reply, orders, receipts, operator takeover, comments."""

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import Customer, Order
from app.db.session import SessionLocal
from app.services import catalog, customers, notify, orders, payments, shop_settings
from app.services.ai.sales_agent import AgentReply, SalesAgent
from app.services.catalog import money
from app.services.debounce import Debouncer
from app.services.instagram.client import instagram
from app.services.state import state

logger = logging.getLogger(__name__)

agent = SalesAgent()
debouncer = Debouncer(settings.DEBOUNCE_SECONDS)


def ig_key(instagram_id: str) -> str:
    return f"ig:{instagram_id}"


async def handle_webhook(body: dict[str, Any]) -> None:
    if body.get("object") != "instagram":
        return
    for entry in body.get("entry") or []:
        for event in entry.get("messaging") or []:
            try:
                await handle_messaging_event(event)
            except Exception:  # noqa: BLE001
                logger.exception("Instagram messaging event failed")
        for change in entry.get("changes") or []:
            if change.get("field") == "comments":
                try:
                    await handle_comment(change.get("value") or {})
                except Exception:  # noqa: BLE001
                    logger.exception("Instagram comment event failed")


async def handle_messaging_event(event: dict[str, Any]) -> None:
    message = event.get("message") or {}
    if not message or message.get("is_deleted"):
        return
    sender = str((event.get("sender") or {}).get("id") or "")
    recipient = str((event.get("recipient") or {}).get("id") or "")

    if message.get("is_echo"):
        # Our own account sent this. If it wasn't the bot, a human replied from the Instagram app.
        mid = str(message.get("mid") or "")
        if mid and mid not in instagram.sent_ids and message.get("text"):
            async with SessionLocal() as session:
                customer = await customers.get_or_create_instagram(session, recipient)
                await customers.log_message(session, customer, "operator", message["text"], "instagram")
            await state.pause_ai(ig_key(recipient))
        return

    if not sender:
        return
    text = str(message.get("text") or "").strip()
    images = [
        a.get("payload", {}).get("url")
        for a in message.get("attachments") or []
        if a.get("type") == "image" and a.get("payload", {}).get("url")
    ]

    async with SessionLocal() as session:
        customer = await customers.get_or_create_instagram(session, sender)
        if images and not text:
            if await _maybe_receipt(session, customer, images[0]):
                return
            text = "[mijoz rasm yubordi]"
        if not text:
            text = "[mijoz ovozli xabar yoki fayl yubordi]"
        await customers.log_message(session, customer, "user", text, "instagram")
        customer_id = customer.id

    if await state.is_ai_paused(ig_key(sender)):
        return

    async def run(merged: str) -> None:
        await reply_with_ai(customer_id, sender, merged)

    debouncer.push(ig_key(sender), text, run)


async def _maybe_receipt(session: AsyncSession, customer: Customer, image_url: str) -> bool:
    """A picture right after a card order is treated as the payment receipt."""
    stmt = (
        select(Order)
        .where(
            Order.customer_id == customer.id,
            Order.status == "new",
            Order.payment_method == "card",
            Order.receipt_file_id.is_(None),
        )
        .order_by(Order.id.desc())
        .limit(1)
    )
    order = (await session.execute(stmt)).scalar_one_or_none()
    if order is None:
        return False
    order.receipt_file_id = image_url[:255]
    await session.commit()
    await customers.log_message(session, customer, "user", f"[to'lov cheki yuborildi, buyurtma #{order.id}]", "instagram")
    lang = customer.language
    await instagram.send_text(
        customer.instagram_id or "",
        "Спасибо, чек получен ✅ Проверим оплату и подтвердим заказ." if lang == "ru"
        else "Rahmat, chek qabul qilindi ✅ To'lovni tekshirib, buyurtmani tasdiqlaymiz.",
    )
    await notify.send_to_admins(
        f"🧾 Instagram chek: buyurtma #{order.id}, {money(order.total)}\n{image_url}",
        notify.order_admin_keyboard(order.id),
    )
    return True


async def reply_with_ai(customer_id: int, instagram_id: str, text: str) -> None:
    async with SessionLocal() as session:
        customer = await session.get(Customer, customer_id)
        if customer is None or await state.is_ai_paused(ig_key(instagram_id)):
            return
        result = await agent.reply(session, customer, text, channel="instagram")
        await _send_reply(session, customer, result)
        if result.order is not None:
            await _place_order(session, customer, result)
        if result.needs_human:
            await notify.notify_needs_human(customer, text, "Instagram")


async def _send_reply(session: AsyncSession, customer: Customer, result: AgentReply) -> None:
    ig_id = customer.instagram_id or ""
    await instagram.send_text(ig_id, result.text)
    await customers.log_message(session, customer, "ai", result.text, "instagram")
    # show the cover of the first recommended book (only while browsing, not while ordering)
    if result.order is None and result.book_ids:
        books = await catalog.get_books(session, result.book_ids[:1])
        if books and books[0].image_url:
            await instagram.send_image(ig_id, books[0].image_url)


async def _place_order(session: AsyncSession, customer: Customer, result: AgentReply) -> None:
    intent = result.order
    assert intent is not None
    books = {b.id: b for b in await catalog.get_books(session, [i for i, _ in intent.items])}
    lines = [(books[i], q) for i, q in intent.items if i in books]
    ig_id = customer.instagram_id or ""
    lang = customer.language
    if not lines:
        return
    draft = orders.OrderDraft(
        full_name=intent.full_name,
        phone=intent.phone,
        delivery_type=intent.delivery_type,
        address=intent.address,
        payment_method=intent.payment_method,
    )
    try:
        order = await orders.create_order(session, customer, lines, draft, channel="instagram")
    except orders.OrderError as exc:
        logger.warning("Instagram order failed: %s", exc)
        await instagram.send_text(
            ig_id,
            "Kechirasiz, tanlangan kitob yetarli miqdorda qolmadi. Menejerimiz siz bilan bog'lanadi.",
        )
        await notify.notify_needs_human(customer, f"Buyurtma yaratilmadi: {exc}", "Instagram")
        return

    msg = [f"✅ Buyurtmangiz #{order.id} qabul qilindi!", orders.order_summary(order, lang)]
    payment = await payments.start_payment(session, order) if order.payment_method == "card" else None
    if payment is not None:  # TolovAPI confirms the transfer automatically
        msg.append(payments.payment_text(payment, order, lang))
    elif order.payment_method == "card":
        cfg = await shop_settings.get_all(session)
        msg.append(
            f"💳 To'lov uchun karta: {cfg['card_number']} ({cfg['card_holder']})\n"
            "To'lovdan so'ng chek skrinshotini shu yerga yuboring."
        )
    else:
        msg.append("Tez orada siz bilan bog'lanamiz.")
    text = "\n\n".join(msg)
    await instagram.send_text(ig_id, text)
    await customers.log_message(session, customer, "ai", text, "instagram")
    await notify.notify_new_order(order)


async def handle_comment(value: dict[str, Any]) -> None:
    """Reply to a post comment privately in DMs (Instagram "private reply"), if enabled in settings."""
    comment_id = str(value.get("id") or "")
    text = str(value.get("text") or "").strip()
    author = str((value.get("from") or {}).get("id") or "")
    if not comment_id or not text or not author:
        return
    async with SessionLocal() as session:
        cfg = await shop_settings.get_all(session)
        if cfg.get("comment_auto_dm") != "1":
            return
        customer = await customers.get_or_create_instagram(session, author)
        username = (value.get("from") or {}).get("username")
        if username and not customer.username:
            customer.username = username
        question = f"[post ostidagi izoh] {text}"
        await customers.log_message(session, customer, "user", question, "instagram")
        result = await agent.reply(session, customer, question, channel="instagram")
        if await instagram.private_reply_to_comment(comment_id, result.text):
            await customers.log_message(session, customer, "ai", result.text, "instagram")
