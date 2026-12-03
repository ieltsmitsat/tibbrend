"""Demo catalog for local testing (not loaded in production)."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Book, Category

DEMO = [
    ("Badiiy adabiyot", "Художественная литература", [
        ("O'tkan kunlar", "Abdulla Qodiriy", 65000, 12, "o'zbek", 416, "qattiq muqova",
         "O'zbek adabiyotidagi birinchi roman. Otabek va Kumush muhabbati, XIX asr Turkiston hayoti.",
         "roman, klassika, tarixiy, muhabbat"),
        ("Alkimyogar", "Paulo Koelo", 55000, 8, "o'zbek", 192, "yumshoq muqova",
         "Orzusi ortidan yo'lga chiqqan cho'pon yigit Santyago haqida falsafiy qissa.",
         "motivatsiya, falsafa, orzu, sayohat"),
        ("Kichkina shahzoda", "Antuan de Sent-Ekzyuperi", 39000, 0, "o'zbek", 112, "qattiq muqova",
         "Kattalar va bolalar uchun do'stlik, mehr va mas'uliyat haqidagi ertak-qissa.",
         "ertak, bolalar, do'stlik, sovg'a"),
    ]),
    ("Shaxsiy rivojlanish", "Саморазвитие", [
        ("Atom odatlar", "Jeyms Klir", 79000, 20, "o'zbek", 320, "yumshoq muqova",
         "Kichik odatlar orqali katta natijaga erishish: yaxshi odat shakllantirish va yomonidan qutulish usullari.",
         "atomic habits, odat, intizom, motivatsiya, samaradorlik"),
        ("Boy ota, kambag'al ota", "Robert Kiyosaki", 69000, 5, "o'zbek", 288, "yumshoq muqova",
         "Moliyaviy savodxonlik, pul va investitsiya haqida mashhur kitob.",
         "pul, moliya, investitsiya, biznes, boylik"),
    ]),
    ("Bolalar uchun", "Детские книги", [
        ("Sehrli ertaklar to'plami", "Turli mualliflar", 45000, 15, "o'zbek", 96, "qattiq muqova",
         "3-8 yoshli bolalar uchun rangli rasmli ertaklar.", "ertak, bolalar, rasmli, kichkintoylar"),
    ]),
]


async def seed_demo(session: AsyncSession) -> None:
    if (await session.execute(select(func.count(Book.id)))).scalar():
        return
    for order, (name_uz, name_ru, books) in enumerate(DEMO):
        cat = Category(name_uz=name_uz, name_ru=name_ru, sort_order=order)
        session.add(cat)
        await session.flush()
        for title, author, price, stock, lang, pages, cover, desc, kw in books:
            session.add(Book(title=title, author=author, price=price, stock=stock, language=lang, pages=pages,
                             cover_type=cover, description=desc, keywords=kw, category_id=cat.id))
    await session.commit()
