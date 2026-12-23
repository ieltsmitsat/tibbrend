"""Reply and inline keyboards."""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    WebAppInfo,
)

from app.bot.texts import t
from app.core.config import settings
from app.db.models import Book, CartItem, Category, Order
from app.services.catalog import money
from app.services.orders import address_text, find_location

PAGE_SIZE = 8


def lang_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang:uz"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
            ]
        ]
    )


def main_menu(lang: str) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text=t("btn_catalog", lang)), KeyboardButton(text=t("btn_search", lang))],
        [KeyboardButton(text=t("btn_cart", lang)), KeyboardButton(text=t("btn_orders", lang))],
        [KeyboardButton(text=t("btn_contact", lang)), KeyboardButton(text=t("btn_lang", lang))],
    ]
    if settings.WEBAPP_URL:
        rows.insert(0, [KeyboardButton(text=t("btn_shop", lang), web_app=WebAppInfo(url=webapp_url(lang)))])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def webapp_url(lang: str) -> str:
    sep = "&" if "?" in settings.WEBAPP_URL else "?"
    return f"{settings.WEBAPP_URL}{sep}lang={lang}"


def open_shop_kb(lang: str) -> InlineKeyboardMarkup | None:
    """Inline 'open shop' button under the welcome message."""
    if not settings.WEBAPP_URL:
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t("btn_shop", lang), web_app=WebAppInfo(url=webapp_url(lang)))]]
    )


def categories_kb(categories: list[Category], lang: str) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=t("all_books", lang), callback_data="cat:0:0")]]
    for c in categories:
        rows.append([InlineKeyboardButton(text=c.name(lang), callback_data=f"cat:{c.id}:0")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def books_kb(books: list[Book], category_id: int, page: int, lang: str) -> InlineKeyboardMarkup:
    start = page * PAGE_SIZE
    chunk = books[start : start + PAGE_SIZE]
    rows = [
        [
            InlineKeyboardButton(
                text=f"{'' if b.in_stock else '⛔ '}{b.title} — {money(b.price)}", callback_data=f"book:{b.id}"
            )
        ]
        for b in chunk
    ]
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="◀️", callback_data=f"cat:{category_id}:{page - 1}"))
    if start + PAGE_SIZE < len(books):
        nav.append(InlineKeyboardButton(text="▶️", callback_data=f"cat:{category_id}:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(text=t("back", lang), callback_data="cats")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def book_list_kb(books: list[Book]) -> InlineKeyboardMarkup:
    """Buttons for books the AI recommended or a search found."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"📖 {b.title} — {money(b.price)}", callback_data=f"book:{b.id}")]
            for b in books
        ]
    )


def book_kb(book: Book, lang: str) -> InlineKeyboardMarkup:
    rows = []
    if book.in_stock:
        rows.append(
            [
                InlineKeyboardButton(text=t("add_cart", lang), callback_data=f"add:{book.id}"),
                InlineKeyboardButton(text=t("buy_now", lang), callback_data=f"buy:{book.id}"),
            ]
        )
    rows.append([InlineKeyboardButton(text=t("back", lang), callback_data=f"cat:{book.category_id or 0}:0")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cart_kb(items: list[CartItem], lang: str) -> InlineKeyboardMarkup:
    rows = []
    for it in items:
        rows.append(
            [
                InlineKeyboardButton(text="➖", callback_data=f"cq:{it.book_id}:-1"),
                InlineKeyboardButton(text=f"{it.book.title[:24]} × {it.quantity}", callback_data=f"book:{it.book_id}"),
                InlineKeyboardButton(text="➕", callback_data=f"cq:{it.book_id}:1"),
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(text=t("clear_cart", lang), callback_data="cart:clear"),
            InlineKeyboardButton(text=t("checkout", lang), callback_data="cart:checkout"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def phone_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t("btn_share_phone", lang), request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def location_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t("btn_location", lang), request_location=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def saved_addresses_kb(saved: list[Order], lang: str) -> InlineKeyboardMarkup:
    rows = []
    for o in saved:
        label = " ".join(address_text(o.address).split())
        if not label:  # only a map point was sent
            label = t("map_point", lang) + " {:.4f}, {:.4f}".format(*(find_location(o.address) or (0, 0)))
        rows.append([InlineKeyboardButton(text=f"📍 {label[:50]}", callback_data=f"addr:{o.id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def delivery_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_delivery", lang), callback_data="dl:delivery")],
            [InlineKeyboardButton(text=t("btn_post", lang), callback_data="dl:post")],
            [InlineKeyboardButton(text=t("btn_pickup", lang), callback_data="dl:pickup")],
        ]
    )


def payment_kb(lang: str, cash_allowed: bool) -> InlineKeyboardMarkup:
    row = [InlineKeyboardButton(text=t("btn_card", lang), callback_data="pay:card")]
    if cash_allowed:
        row.append(InlineKeyboardButton(text=t("btn_cash", lang), callback_data="pay:cash"))
    return InlineKeyboardMarkup(inline_keyboard=[row])


def confirm_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t("btn_confirm", lang), callback_data="ok:yes"),
                InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="ok:no"),
            ]
        ]
    )


remove_kb = ReplyKeyboardRemove()
