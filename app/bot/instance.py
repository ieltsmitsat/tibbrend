"""Shared aiogram Bot and Dispatcher."""

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage

from app.core.config import settings


def _storage() -> object:
    if settings.REDIS_URL:
        from aiogram.fsm.storage.redis import RedisStorage

        return RedisStorage.from_url(settings.REDIS_URL)
    return MemoryStorage()


# A syntactically valid placeholder lets the app (admin panel, Instagram) start without a bot token.
bot = Bot(
    token=settings.BOT_TOKEN or "123456:placeholder-token-bot-disabled",
    default=DefaultBotProperties(parse_mode=None),
)
dp = Dispatcher(storage=_storage())  # type: ignore[arg-type]
