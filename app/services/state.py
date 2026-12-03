"""Small key/value state with expiry: AI pause after human takeover, Instagram reply windows.

Uses Redis when REDIS_URL is set (needed if you run more than one instance), otherwise memory.
"""

import time
from typing import Any

from app.core.config import settings


class StateStore:
    def __init__(self) -> None:
        self._mem: dict[str, tuple[str, float]] = {}
        self._redis: Any = None
        if settings.REDIS_URL:
            from redis.asyncio import from_url

            self._redis = from_url(settings.REDIS_URL, decode_responses=True)

    async def set(self, key: str, value: str, ttl_seconds: int) -> None:
        if self._redis is not None:
            await self._redis.set(key, value, ex=ttl_seconds)
            return
        self._mem[key] = (value, time.monotonic() + ttl_seconds)

    async def get(self, key: str) -> str | None:
        if self._redis is not None:
            value = await self._redis.get(key)
            return str(value) if value is not None else None
        item = self._mem.get(key)
        if item is None:
            return None
        if item[1] < time.monotonic():
            self._mem.pop(key, None)
            return None
        return item[0]

    async def delete(self, key: str) -> None:
        if self._redis is not None:
            await self._redis.delete(key)
            return
        self._mem.pop(key, None)

    # --- AI pause after an operator writes manually -------------------------------------
    async def pause_ai(self, chat_key: str, seconds: int | None = None) -> None:
        await self.set(f"pause:{chat_key}", "1", seconds or settings.HUMAN_TAKEOVER_SECONDS)

    async def resume_ai(self, chat_key: str) -> None:
        await self.delete(f"pause:{chat_key}")

    async def is_ai_paused(self, chat_key: str) -> bool:
        return await self.get(f"pause:{chat_key}") is not None


state = StateStore()
