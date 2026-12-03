"""Injects a DB session and the current Customer into every private-chat handler."""

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import Chat, TelegramObject, User

from app.db.session import SessionLocal
from app.services import customers


class DbMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        async with SessionLocal() as session:
            data["session"] = session
            user: User | None = data.get("event_from_user")
            chat: Chat | None = data.get("event_chat")
            is_private = chat is None or chat.type == "private"
            if user is not None and not user.is_bot and is_private:
                customer = await customers.get_or_create_telegram(
                    session, user.id, user.full_name, user.username
                )
                data["customer"] = customer
                data["lang"] = customer.language or "uz"
            return await handler(event, data)
