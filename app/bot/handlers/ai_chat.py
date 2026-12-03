"""Any free-text message in a private chat goes to the AI sales consultant."""

import logging

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot import keyboards as kb
from app.bot.instance import bot
from app.core.config import settings
from app.db.models import Customer
from app.db.session import SessionLocal
from app.services import catalog, customers, notify
from app.services.ai.sales_agent import SalesAgent
from app.services.debounce import Debouncer
from app.services.state import state

logger = logging.getLogger(__name__)

router = Router(name="ai_chat")
router.message.filter(F.chat.type == "private")

agent = SalesAgent()
debouncer = Debouncer(settings.DEBOUNCE_SECONDS)


def tg_key(telegram_id: int) -> str:
    return f"tg:{telegram_id}"


async def answer_with_ai(customer_id: int, chat_id: int, text: str) -> None:
    async with SessionLocal() as session:
        customer = await session.get(Customer, customer_id)
        if customer is None or await state.is_ai_paused(tg_key(chat_id)):
            return
        try:
            await bot.send_chat_action(chat_id, ChatAction.TYPING)
        except Exception:  # noqa: BLE001
            pass
        result = await agent.reply(session, customer, text, channel="telegram")
        books = await catalog.get_books(session, result.book_ids)
        markup = kb.book_list_kb(books) if books else None
        await bot.send_message(chat_id, result.text, reply_markup=markup)
        await customers.log_message(session, customer, "ai", result.text, "telegram")
        if result.needs_human:
            await notify.notify_needs_human(customer, text, "Telegram")


@router.message(F.text)
async def on_text(message: Message, session: AsyncSession, customer: Customer) -> None:
    text = (message.text or "").strip()
    if not text or text.startswith("/"):
        return
    await customers.log_message(session, customer, "user", text, "telegram")
    if await state.is_ai_paused(tg_key(message.chat.id)):
        return  # an operator is handling this chat
    customer_id, chat_id = customer.id, message.chat.id

    async def handler(merged: str) -> None:
        await answer_with_ai(customer_id, chat_id, merged)

    debouncer.push(tg_key(chat_id), text, handler)


@router.message(F.voice | F.photo | F.sticker | F.video | F.document)
async def on_media(message: Message, lang: str) -> None:
    await message.answer(
        "Iltimos, savolingizni matn ko'rinishida yozing ✍️"
        if lang != "ru"
        else "Пожалуйста, напишите ваш вопрос текстом ✍️"
    )
