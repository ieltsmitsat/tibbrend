"""Shop settings stored in the database, with defaults; editable from the admin panel."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ShopSetting

DEFAULTS: dict[str, str] = {
    "shop_name": "Kitob Do'koni",
    "assistant_name": "Madina",
    "about": "Biz badiiy, ilmiy, biznes va bolalar kitoblarini sotamiz. Barcha kitoblar original nashr.",
    "card_number": "8600 0000 0000 0000",
    "card_holder": "Ism Familiya",
    "delivery_price": "25000",
    "free_delivery_from": "300000",
    "delivery_info": "Toshkent bo'ylab 1 kunda, viloyatlarga BTS/pochta orqali 2-4 kunda yetkaziladi.",
    "pickup_address": "Toshkent sh., manzilni admin paneldan kiriting",
    "working_hours": "Har kuni 09:00 - 21:00",
    "contact_phone": "+998 90 000 00 00",
    "contact_telegram": "@admin",
    "courier_ids": "",  # Telegram IDs allowed into the courier bot, comma separated
    "cash_on_delivery": "1",  # 1 = naqd to'lov (yetkazib berilganda) ruxsat etilgan
    "comment_auto_dm": "0",  # 1 = post ostidagi izohlarga Direct'da AI javob yuboradi
    "extra_instructions": "",  # admin's own rules for the AI (tone, promotions, etc.)
}


async def get_all(session: AsyncSession) -> dict[str, str]:
    rows = (await session.execute(select(ShopSetting))).scalars().all()
    data = dict(DEFAULTS)
    data.update({r.key: r.value for r in rows})
    return data


async def update(session: AsyncSession, values: dict[str, str]) -> dict[str, str]:
    for key, value in values.items():
        if key not in DEFAULTS:
            continue
        row = await session.get(ShopSetting, key)
        if row is None:
            session.add(ShopSetting(key=key, value=str(value)))
        else:
            row.value = str(value)
    await session.commit()
    return await get_all(session)


def as_int(data: dict[str, str], key: str) -> int:
    try:
        return int(str(data.get(key, "0")).replace(" ", ""))
    except ValueError:
        return 0
