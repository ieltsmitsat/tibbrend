"""Merge a burst of short messages ("salom", "kitob bormi", "Atomic Habits") into one AI request."""

import asyncio
import logging
from collections.abc import Awaitable, Callable

logger = logging.getLogger(__name__)

Handler = Callable[[str], Awaitable[None]]


class Debouncer:
    def __init__(self, delay: float) -> None:
        self.delay = delay
        self._buffers: dict[str, list[str]] = {}
        self._tasks: dict[str, asyncio.Task[None]] = {}

    def push(self, key: str, text: str, handler: Handler) -> None:
        self._buffers.setdefault(key, []).append(text)
        task = self._tasks.get(key)
        if task and not task.done():
            task.cancel()
        self._tasks[key] = asyncio.create_task(self._fire(key, handler))

    async def _fire(self, key: str, handler: Handler) -> None:
        try:
            await asyncio.sleep(self.delay)
        except asyncio.CancelledError:
            return
        parts = self._buffers.pop(key, [])
        self._tasks.pop(key, None)
        if not parts:
            return
        try:
            await handler("\n".join(parts))
        except Exception:  # noqa: BLE001
            logger.exception("Debounced handler failed for %s", key)
