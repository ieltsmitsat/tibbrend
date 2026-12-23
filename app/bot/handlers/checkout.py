"""Checkout flow: name → phone → delivery → address → payment → confirm → (receipt)."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot import keyboards as kb
from app.bot.texts import t
from app.db.models import Book, Customer
from app.services import catalog, notify, orders, payments, shop_settings
from app.services.catalog import money
from app.services.orders import normalize_phone

router = Router(name="checkout")
router.message.filter(F.chat.type == "private")
router.callback_query.filter(F.message.chat.type == "private")


class Checkout(StatesGroup):
    name = State()
    phone = State()
    delivery = State()
    address = State()
    payment = State()
    confirm = State()
    receipt = State()


async def _lines(session: AsyncSession, customer: Customer, data: dict[str, object]) -> list[tuple[Book, int]]:
    if data.get("book_id"):
        book = await catalog.get_book(session, int(str(data["book_id"])))
        return [(book, 1)] if book else []
    return [(it.book, it.quantity) for it in await orders.get_cart(session, customer.id)]


async def _start(message: Message, state: FSMContext, customer: Customer, lang: str, book_id: int | None) -> None:
    """Name and phone are asked only if the customer has not given them before."""
    await state.clear()
    await state.update_data(book_id=book_id)
    if customer.full_name:
        await state.update_data(full_name=customer.full_name)
    else:
        await state.set_state(Checkout.name)
        await message.answer(t("ask_name", lang), reply_markup=kb.remove_kb)
        return
    if customer.phone:
        await state.update_data(phone=customer.phone)
        await _ask_delivery(message, state, lang)
    else:
        await state.set_state(Checkout.phone)
        await message.answer(t("ask_phone", lang), reply_markup=kb.phone_kb(lang))


async def _ask_delivery(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(Checkout.delivery)
    await message.answer(t("ask_delivery", lang), reply_markup=kb.delivery_kb(lang))


@router.callback_query(F.data.startswith("buy:"))
async def buy_now(call: CallbackQuery, state: FSMContext, session: AsyncSession, customer: Customer, lang: str) -> None:
    book = await catalog.get_book(session, int((call.data or "buy:0").split(":")[1]))
    if book is None or not book.in_stock:
        await call.answer(t("out_of_stock", lang), show_alert=True)
        return
    await _start(call.message, state, customer, lang, book.id)  # type: ignore[arg-type]
    await call.answer()


@router.callback_query(F.data == "cart:checkout")
async def checkout_cart(call: CallbackQuery, state: FSMContext, session: AsyncSession, customer: Customer, lang: str) -> None:
    if not await orders.get_cart(session, customer.id):
        await call.answer(t("cart_empty", lang), show_alert=True)
        return
    await _start(call.message, state, customer, lang, None)  # type: ignore[arg-type]
    await call.answer()


@router.message(Checkout.name, F.text)
async def got_name(message: Message, state: FSMContext, session: AsyncSession, customer: Customer, lang: str) -> None:
    name = (message.text or "").strip()[:100]
    customer.full_name = name  # remembered right away, not only after the order is placed
    await session.commit()
    await state.update_data(full_name=name)
    if customer.phone:
        await state.update_data(phone=customer.phone)
        await _ask_delivery(message, state, lang)
        return
    await state.set_state(Checkout.phone)
    await message.answer(t("ask_phone", lang), reply_markup=kb.phone_kb(lang))


@router.message(Checkout.phone, F.contact | F.text)
async def got_phone(message: Message, state: FSMContext, session: AsyncSession, customer: Customer, lang: str) -> None:
    raw = message.contact.phone_number if message.contact else (message.text or "")
    phone = normalize_phone(raw)
    if phone is None:
        await message.answer(t("bad_phone", lang))
        return
    customer.phone = phone
    await session.commit()
    await state.update_data(phone=phone)
    await message.answer("👍", reply_markup=kb.remove_kb)
    await _ask_delivery(message, state, lang)


@router.callback_query(Checkout.delivery, F.data.startswith("dl:"))
async def got_delivery(call: CallbackQuery, state: FSMContext, session: AsyncSession, customer: Customer, lang: str) -> None:
    delivery = (call.data or "").split(":")[1]
    await state.update_data(delivery_type=delivery)
    await call.answer()
    if delivery != "pickup":
        await state.set_state(Checkout.address)
        if delivery == "post":
            await call.message.answer(t("ask_post_address", lang), reply_markup=kb.remove_kb)  # type: ignore[union-attr]
        else:
            await call.message.answer(t("ask_address", lang), reply_markup=kb.location_kb(lang))  # type: ignore[union-attr]
        saved = await orders.saved_addresses(session, customer.id, delivery)
        if saved:
            await call.message.answer(t("saved_addresses", lang), reply_markup=kb.saved_addresses_kb(saved, lang))  # type: ignore[union-attr]
        return
    await state.update_data(address="")
    await _ask_payment(call.message, state, session, lang)  # type: ignore[arg-type]


@router.callback_query(Checkout.address, F.data.startswith("addr:"))
async def got_saved_address(call: CallbackQuery, state: FSMContext, session: AsyncSession, customer: Customer, lang: str) -> None:
    order = await orders.get_order(session, int((call.data or "addr:0").split(":")[1]))
    await call.answer()
    if order is None or order.customer_id != customer.id:
        return
    await _set_address(call.message, state, session, lang, order.address)  # type: ignore[arg-type]


@router.message(Checkout.address, F.location | F.text)
async def got_address(message: Message, state: FSMContext, session: AsyncSession, lang: str) -> None:
    if message.location and (await state.get_data())["delivery_type"] == "post":  # the post needs a written address
        await message.answer(t("ask_post_address", lang))
        return
    if message.location:
        address = orders.location_link(message.location.latitude, message.location.longitude)
    else:
        address = (message.text or "").strip()[:500]
    await _set_address(message, state, session, lang, address)


async def _set_address(message: Message, state: FSMContext, session: AsyncSession, lang: str, address: str) -> None:
    if (await state.get_data())["delivery_type"] == "delivery" and orders.outside_tashkent(address):
        await message.answer(t("only_tashkent", lang), reply_markup=kb.remove_kb)
        await _ask_delivery(message, state, lang)
        return
    await state.update_data(address=address)
    await message.answer("👍", reply_markup=kb.remove_kb)
    await _ask_payment(message, state, session, lang)


async def _ask_payment(message: Message, state: FSMContext, session: AsyncSession, lang: str) -> None:
    cfg = await shop_settings.get_all(session)
    by_post = (await state.get_data())["delivery_type"] == "post"
    await state.set_state(Checkout.payment)
    text = t("post_card_only", lang) if by_post else t("ask_payment", lang)
    await message.answer(text, reply_markup=kb.payment_kb(lang, cfg["cash_on_delivery"] == "1" and not by_post))


@router.callback_query(Checkout.payment, F.data.startswith("pay:"))
async def got_payment(call: CallbackQuery, state: FSMContext, session: AsyncSession, customer: Customer, lang: str) -> None:
    if call.data == "pay:cash" and (await state.get_data())["delivery_type"] == "post":  # button of an older message
        await call.answer(t("post_card_only", lang), show_alert=True)
        return
    await state.update_data(payment_method="cash" if call.data == "pay:cash" else "card")
    data = await state.get_data()
    lines = await _lines(session, customer, data)
    items_total = sum(b.price * q for b, q in lines)
    delivery_price = await orders.calc_delivery(session, items_total, str(data["delivery_type"]))
    uz = lang != "ru"
    summary = [f"• {b.title} × {q} = {money(b.price * q)}" for b, q in lines]
    if data["delivery_type"] != "pickup":
        summary.append(f"{orders.delivery_label(str(data['delivery_type']), lang)}: {money(delivery_price) if delivery_price else ('bepul' if uz else 'бесплатно')}")
        summary.append(f"📍 {data['address']}")
    else:
        summary.append("🏬 " + ("Olib ketish" if uz else "Самовывоз"))
    summary.append(f"👤 {data['full_name']}, 📞 {data['phone']}")
    summary.append(f"💰 {'Jami' if uz else 'Итого'}: {money(items_total + delivery_price)}")
    await state.set_state(Checkout.confirm)
    await call.message.answer(t("confirm_order", lang, summary="\n".join(summary)), reply_markup=kb.confirm_kb(lang))  # type: ignore[union-attr]
    await call.answer()


@router.callback_query(Checkout.confirm, F.data.startswith("ok:"))
async def confirm(call: CallbackQuery, state: FSMContext, session: AsyncSession, customer: Customer, lang: str) -> None:
    msg: Message = call.message  # type: ignore[assignment]
    await call.answer()
    if call.data == "ok:no":
        await state.clear()
        await msg.answer(t("cancelled", lang), reply_markup=kb.main_menu(lang))
        return
    data = await state.get_data()
    lines = await _lines(session, customer, data)
    draft = orders.OrderDraft(
        full_name=str(data["full_name"]),
        phone=str(data["phone"]),
        delivery_type=str(data["delivery_type"]),
        address=str(data.get("address") or ""),
        payment_method=str(data["payment_method"]),
    )
    try:
        order = await orders.create_order(session, customer, lines, draft, channel="telegram")
    except orders.OrderError as exc:
        await state.clear()
        title = str(exc).split(":", 1)[1] if ":" in str(exc) else ""
        await msg.answer(t("stock_error", lang, title=title), reply_markup=kb.main_menu(lang))
        return
    if not data.get("book_id"):
        await orders.clear_cart(session, customer.id)
    await msg.edit_reply_markup(reply_markup=None)
    await msg.answer(t("order_created", lang, id=order.id), reply_markup=kb.main_menu(lang))
    await notify.notify_new_order(order)

    if order.payment_method == "card":
        payment = await payments.start_payment(session, order)
        if payment is not None:  # TolovAPI confirms the transfer by itself
            await state.clear()
            await msg.answer(payments.payment_text(payment, order, lang))
            return
        cfg = await shop_settings.get_all(session)
        await state.set_state(Checkout.receipt)
        await state.update_data(order_id=order.id)
        await msg.answer(
            t("pay_card", lang, card=cfg["card_number"], holder=cfg["card_holder"], total=money(order.total))
        )
    else:
        await state.clear()


@router.callback_query(F.data.startswith("repay:"))
async def repay(call: CallbackQuery, session: AsyncSession, customer: Customer, lang: str) -> None:
    """New TolovAPI payment after the previous 5-minute reservation expired."""
    order = await orders.get_order(session, int((call.data or "repay:0").split(":")[1]))
    if order is None or order.customer_id != customer.id:
        await call.answer()
        return
    if order.is_paid:
        await call.answer(t("pay_paid", lang, id=order.id), show_alert=True)
        return
    payment = await payments.start_payment(session, order)
    await call.answer()
    if call.message is not None:
        await call.message.edit_reply_markup(reply_markup=None)  # type: ignore[union-attr]
        await call.message.answer(payments.payment_text(payment, order, lang) if payment else t("pay_unavailable", lang))  # type: ignore[union-attr]


@router.message(Checkout.receipt, F.photo | F.document)
async def got_receipt(message: Message, state: FSMContext, session: AsyncSession, lang: str) -> None:
    data = await state.get_data()
    order = await orders.get_order(session, int(data["order_id"]))
    await state.clear()
    if order is None:
        return
    file_id = message.photo[-1].file_id if message.photo else message.document.file_id  # type: ignore[union-attr]
    order.receipt_file_id = file_id
    await session.commit()
    await message.answer(t("receipt_received", lang))
    await notify.send_receipt(order, file_id, is_photo=bool(message.photo))
