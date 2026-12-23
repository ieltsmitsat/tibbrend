"""Shared aiogram bots (shop and courier) and the shop Dispatcher."""

import os
import ssl
from typing import Any

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.fsm.storage.memory import MemoryStorage
from aiohttp import ClientSession

from app.core.config import settings


class EnvProxySession(AiohttpSession):
    """Honours HTTPS_PROXY / SSL_CERT_FILE (corporate or sandbox proxies). aiohttp ignores them by default."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        cafile = os.environ.get("SSL_CERT_FILE")
        if cafile and os.path.exists(cafile):
            self._connector_init["ssl"] = ssl.create_default_context(cafile=cafile)

    async def create_session(self) -> ClientSession:
        if self._should_reset_connector:
            await self.close()
        if self._session is None or self._session.closed:
            self._session = ClientSession(connector=self._connector_type(**self._connector_init), trust_env=True)
            self._should_reset_connector = False
        return self._session


def _session() -> AiohttpSession:
    if os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy"):
        return EnvProxySession()
    return AiohttpSession()


def _storage() -> object:
    if settings.REDIS_URL:
        from aiogram.fsm.storage.redis import RedisStorage

        return RedisStorage.from_url(settings.REDIS_URL)
    return MemoryStorage()


# A syntactically valid placeholder lets the app (admin panel, Instagram) start without a bot token.
bot = Bot(
    token=settings.BOT_TOKEN or "123456:placeholder-token-bot-disabled",
    session=_session(),
    default=DefaultBotProperties(parse_mode=None),
)
courier_bot = Bot(token=settings.COURIER_BOT_TOKEN or "123456:placeholder-token-bot-disabled", session=_session())
dp = Dispatcher(storage=_storage())  # type: ignore[arg-type]
