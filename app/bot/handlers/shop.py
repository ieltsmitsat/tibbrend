"""Start, language, catalog, search, cart, orders, contact."""

from html import escape

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot import keyboards as kb
from app.bot.texts import all_variants, t
from app.core.config import settings
from app.db.models import Book, Customer
from app.services import catalog, orders, shop_settings
from app.services.catalog import money

router = Router(name="shop")
router.message.filter(F.chat.type == "private")
router.callback_query.filter(F.message.chat.type == "private")

MENU_TEXTS = set().union(
    *(all_variants(k) for k in ("btn_catalog", "btn_search", "btn_cart", "btn_orders", "btn_contact", "btn_lang"))
)


@router.message.middleware()
async def _menu_resets_state(handler, event, data):  # type: ignore[no-untyped-def]
    """Pressing a main-menu button leaves any half-finished flow (checkout, search)."""
    state: FSMContext | None = data.get("state")
    if state is not None and isinstance(event, Message) and event.text in MENU_TEXTS:
        await state.clear()
    return await handler(event, data)


class SearchState(StatesGroup):
    query = State()


def book_caption(book: Book, lang: str) -> str:
    """HTML caption laid out like a title page: title, author, a quote from the blurb, then the facts."""
    uz = lang != "ru"
    lines = [f"📖 <b>{escape(book.title)}</b>"]
    if book.author:
        lines.append(f"<i>{escape(book.author)}</i>")
    if book.description:  # cut before escaping, so a tag or entity is never split (captions are limited to 1024)
        text = book.description
        lines.append(f"\n<blockquote>{escape(text[:400])}{'…' if len(text) > 400 else ''}</blockquote>")
    pages = f"{book.pages} {'bet' if uz else 'стр.'}" if book.pages else ""
    meta = [x for x in [book.language, pages, book.cover_type] if x]
    if meta:
        lines.append("\n" + escape(" · ".join(meta)))
    stock = ("Javonda bor" if uz else "Есть на полке") if book.in_stock else t("out_of_stock", lang)
    lines.append(f"\n<b>{money(book.price)}</b> · {stock}")
    return "\n".join(lines)


async def send_book_card(message: Message, book: Book, lang: str) -> None:
    caption = book_caption(book, lang)
    markup = kb.book_kb(book, lang)
    if book.image_url:
        try:
            await message.answer_photo(book.image_url, caption=caption, reply_markup=markup, parse_mode="HTML")
            return
        except Exception:  # noqa: BLE001 - bad image URL should not break the card
            pass
    await message.answer(caption, reply_markup=markup, parse_mode="HTML")


# --- start / language ----------------------------------------------------------------


class Register(StatesGroup):
    phone = State()


async def send_welcome(message: Message, session: AsyncSession, lang: str) -> None:
    cfg = await shop_settings.get_all(session)
    welcome = t("welcome", lang, shop=escape(cfg["shop_name"]))
    await message.answer(welcome, reply_markup=kb.main_menu(lang), parse_mode="HTML")
    shop_kb = kb.open_shop_kb(lang)
    if shop_kb is not None:
        await message.answer(t("open_shop", lang), reply_markup=shop_kb)


async def ask_registration_phone(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(Register.phone)
    await message.answer(t("reg_phone", lang), reply_markup=kb.phone_kb(lang))


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, session: AsyncSession, customer: Customer) -> None:
    """Language and phone are asked once; after that /start just opens the menu."""
    await state.clear()
    if not customer.lang_chosen:
        await message.answer(t("choose_lang"), reply_markup=kb.lang_kb())
    elif not customer.phone:
        await ask_registration_phone(message, state, customer.language)
    else:
        await send_welcome(message, session, customer.language)


@router.callback_query(F.data.startswith("lang:"))
async def set_lang(call: CallbackQuery, state: FSMContext, session: AsyncSession, customer: Customer) -> None:
    lang = (call.data or "lang:uz").split(":")[1]
    customer.language = "ru" if lang == "ru" else "uz"
    customer.lang_chosen = True
    await session.commit()
    await call.answer()
    if not customer.phone:
        await ask_registration_phone(call.message, state, customer.language)  # type: ignore[arg-type]
    else:
        await send_welcome(call.message, session, customer.language)  # type: ignore[arg-type]


@router.message(Register.phone, F.contact | (F.text & ~F.text.in_(MENU_TEXTS)))  # menu buttons leave the question
async def got_registration_phone(message: Message, state: FSMContext, session: AsyncSession, customer: Customer) -> None:
    raw = message.contact.phone_number if message.contact else (message.text or "")
    phone = orders.normalize_phone(raw)
    if phone is None:
        await message.answer(t("bad_phone", customer.language))
        return
    customer.phone = phone
    await session.commit()
    await state.clear()
    await message.answer(t("phone_saved", customer.language, phone=phone))
    await send_welcome(message, session, customer.language)


@router.message(F.text.in_(all_variants("btn_lang")))
async def change_lang(message: Message) -> None:
    await message.answer(t("choose_lang"), reply_markup=kb.lang_kb())


# --- catalog -------------------------------------------------------------------------


@router.message(F.text.in_(all_variants("btn_catalog")))
async def show_categories(message: Message, session: AsyncSession, lang: str) -> None:
    cats = await catalog.list_categories(session)
    await message.answer(t("categories", lang), reply_markup=kb.categories_kb(cats, lang))


@router.callback_query(F.data == "cats")
async def back_to_categories(call: CallbackQuery, session: AsyncSession, lang: str) -> None:
    cats = await catalog.list_categories(session)
    await call.message.answer(t("categories", lang), reply_markup=kb.categories_kb(cats, lang))  # type: ignore[union-attr]
    await call.answer()


@router.callback_query(F.data.startswith("cat:"))
async def show_books(call: CallbackQuery, session: AsyncSession, lang: str) -> None:
    _, cat_raw, page_raw = (call.data or "cat:0:0").split(":")
    cat_id = int(cat_raw) or None
    books = await catalog.list_books(session, category_id=cat_id)
    if not books:
        await call.answer(t("no_books", lang), show_alert=True)
        return
    markup = kb.books_kb(books, int(cat_raw), int(page_raw), lang)
    msg = call.message
    if msg is not None and msg.text and not msg.photo:  # type: ignore[union-attr]
        await msg.edit_text(t("books_list", lang), reply_markup=markup)  # type: ignore[union-attr]
    else:
        await msg.answer(t("books_list", lang), reply_markup=markup)  # type: ignore[union-attr]
    await call.answer()


@router.callback_query(F.data.startswith("book:"))
async def show_book(call: CallbackQuery, session: AsyncSession, lang: str) -> None:
    book = await catalog.get_book(session, int((call.data or "book:0").split(":")[1]))
    if book is None or not book.is_active:
        await call.answer(t("out_of_stock", lang), show_alert=True)
        return
    await send_book_card(call.message, book, lang)  # type: ignore[arg-type]
    await call.answer()


# --- search --------------------------------------------------------------------------


@router.message(F.text.in_(all_variants("btn_search")))
async def ask_search(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(SearchState.query)
    await message.answer(t("search_prompt", lang))


@router.message(SearchState.query, F.text)
async def do_search(message: Message, state: FSMContext, session: AsyncSession, lang: str) -> None:
    await state.clear()
    query = message.text or ""
    books = await catalog.search(session, query)
    if not books:
        await message.answer(t("search_empty", lang, q=query))
        return
    await message.answer(t("search_found", lang), reply_markup=kb.book_list_kb(books))


# --- cart ----------------------------------------------------------------------------


@router.callback_query(F.data.startswith("add:"))
async def add_to_cart(call: CallbackQuery, session: AsyncSession, customer: Customer, lang: str) -> None:
    book = await catalog.get_book(session, int((call.data or "add:0").split(":")[1]))
    if book is None or not book.in_stock:
        await call.answer(t("out_of_stock", lang), show_alert=True)
        return
    await orders.add_to_cart(session, customer.id, book.id)
    await call.answer(t("added", lang))


async def render_cart(session: AsyncSession, customer: Customer, lang: str) -> tuple[str, object | None]:
    items = await orders.get_cart(session, customer.id)
    if not items:
        return t("cart_empty", lang), None
    lines = [t("cart_title", lang)]
    total = 0
    for it in items:
        subtotal = it.book.price * it.quantity
        total += subtotal
        lines.append(f"• {it.book.title} × {it.quantity} = {money(subtotal)}")
    lines.append(f"\n💰 {'Jami' if lang != 'ru' else 'Итого'}: {money(total)}")
    return "\n".join(lines), kb.cart_kb(items, lang)


@router.message(F.text.in_(all_variants("btn_cart")))
async def show_cart(message: Message, session: AsyncSession, customer: Customer, lang: str) -> None:
    text, markup = await render_cart(session, customer, lang)
    await message.answer(text, reply_markup=markup)  # type: ignore[arg-type]


@router.callback_query(F.data.startswith("cq:"))
async def change_qty(call: CallbackQuery, session: AsyncSession, customer: Customer, lang: str) -> None:
    _, book_id, delta = (call.data or "cq:0:0").split(":")
    await orders.change_cart_quantity(session, customer.id, int(book_id), int(delta))
    text, markup = await render_cart(session, customer, lang)
    await call.message.edit_text(text, reply_markup=markup)  # type: ignore[union-attr, arg-type]
    await call.answer()


@router.callback_query(F.data == "cart:clear")
async def clear_cart(call: CallbackQuery, session: AsyncSession, customer: Customer, lang: str) -> None:
    await orders.clear_cart(session, customer.id)
    await call.message.edit_text(t("cart_empty", lang))  # type: ignore[union-attr]
    await call.answer()


# --- orders / contact ----------------------------------------------------------------


@router.message(F.text.in_(all_variants("btn_orders")))
async def my_orders(message: Message, session: AsyncSession, customer: Customer, lang: str) -> None:
    items = await orders.list_orders(session, customer_id=customer.id, limit=5)
    if not items:
        await message.answer(t("no_orders", lang))
        return
    unpaid = [o for o in items if o.payment_method == "card" and not o.is_paid and o.status == "new"]
    markup = None
    if unpaid and settings.tolovapi_enabled:  # same as "pay again": a fresh 5-minute TolovAPI reservation
        markup = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=t("btn_pay_order", lang, id=o.id), callback_data=f"repay:{o.id}")] for o in unpaid]
        )
    await message.answer("\n\n".join(orders.order_summary(o, lang) for o in items), reply_markup=markup)


@router.message(F.text.in_(all_variants("btn_contact")))
async def contact(message: Message, session: AsyncSession, lang: str) -> None:
    cfg = await shop_settings.get_all(session)
    await message.answer(
        t(
            "contact",
            lang,
            phone=cfg["contact_phone"],
            tg=cfg["contact_telegram"],
            hours=cfg["working_hours"],
            pickup=cfg["pickup_address"],
        )
    )
