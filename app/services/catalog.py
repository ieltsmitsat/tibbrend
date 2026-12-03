"""Book catalog queries and simple relevance search."""

import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Book, Category

_WORD = re.compile(r"[\w'ʻʼ‘’-]+", re.UNICODE)
_STOP = {
    "kitob", "kitobi", "kitobingiz", "bormi", "bor", "qancha", "narxi", "necha", "pul", "va", "bu",
    "menga", "kerak", "sizda", "salom", "assalomu", "alaykum", "книга", "есть", "сколько", "цена",
    "у", "вас", "мне", "нужна", "нужен", "и", "the", "a",
}


def money(amount: int) -> str:
    return f"{amount:,}".replace(",", " ") + " so'm"


def _tokens(text: str) -> list[str]:
    normalized = text.lower().replace("ʻ", "'").replace("ʼ", "'").replace("‘", "'").replace("’", "'")
    return [t for t in _WORD.findall(normalized) if len(t) > 2 and t not in _STOP]


async def list_categories(session: AsyncSession) -> list[Category]:
    stmt = select(Category).where(Category.is_active.is_(True)).order_by(Category.sort_order, Category.id)
    return list((await session.execute(stmt)).scalars().all())


async def list_books(
    session: AsyncSession, category_id: int | None = None, only_active: bool = True
) -> list[Book]:
    stmt = select(Book).options(selectinload(Book.category)).order_by(Book.id.desc())
    if only_active:
        stmt = stmt.where(Book.is_active.is_(True))
    if category_id is not None:
        stmt = stmt.where(Book.category_id == category_id)
    return list((await session.execute(stmt)).scalars().all())


async def get_book(session: AsyncSession, book_id: int) -> Book | None:
    stmt = select(Book).options(selectinload(Book.category)).where(Book.id == book_id)
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_books(session: AsyncSession, ids: list[int]) -> list[Book]:
    if not ids:
        return []
    stmt = select(Book).options(selectinload(Book.category)).where(Book.id.in_(ids), Book.is_active.is_(True))
    found = {b.id: b for b in (await session.execute(stmt)).scalars().all()}
    return [found[i] for i in ids if i in found]


def score_book(book: Book, tokens: list[str]) -> int:
    title = book.title.lower()
    author = book.author.lower()
    other = " ".join(
        [book.keywords.lower(), book.description.lower(), (book.category.name_uz if book.category else "").lower()]
    )
    score = 0
    for t in tokens:
        if t in title:
            score += 5
        if t in author:
            score += 4
        if t in other:
            score += 1
    return score


async def search(session: AsyncSession, query: str, limit: int = 8) -> list[Book]:
    tokens = _tokens(query)
    books = await list_books(session)
    if not tokens:
        return []
    scored = [(score_book(b, tokens), b) for b in books]
    scored = [(s, b) for s, b in scored if s > 0]
    scored.sort(key=lambda x: (-x[0], -x[1].stock))
    return [b for _, b in scored[:limit]]


def book_line(book: Book) -> str:
    """Compact one-line description used as AI context."""
    parts = [f"[ID:{book.id}] «{book.title}»"]
    if book.author:
        parts.append(f"muallif: {book.author}")
    parts.append(f"narx: {money(book.price)}")
    parts.append("mavjud" if book.in_stock else "HOZIR MAVJUD EMAS")
    if book.category:
        parts.append(f"janr: {book.category.name_uz}")
    if book.language:
        parts.append(f"til: {book.language}")
    if book.pages:
        parts.append(f"{book.pages} bet")
    if book.cover_type:
        parts.append(book.cover_type)
    line = ", ".join(parts)
    if book.description:
        line += f". Tavsif: {book.description[:300]}"
    return line


async def build_ai_context(session: AsyncSession, query: str, max_books: int = 40) -> str:
    """Catalog context for the AI: best matches first, then the rest of the catalog up to a limit."""
    matches = await search(session, query, limit=10)
    all_books = await list_books(session)
    seen = {b.id for b in matches}
    rest = [b for b in all_books if b.id not in seen]
    chosen = matches + rest[: max(0, max_books - len(matches))]
    lines = [book_line(b) for b in chosen]
    header = f"Katalogda jami {len(all_books)} ta kitob."
    if matches:
        header += f" Savolga eng mos {len(matches)} tasi birinchi berilgan."
    return header + "\n" + "\n".join(lines)
