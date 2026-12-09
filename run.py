"""Start the web server (admin panel + Instagram webhook) and the Telegram bot together."""

import asyncio
import logging

import uvicorn

from app.api.main import app
from app.bot.instance import bot, dp
from app.bot.setup import setup_dispatcher
from app.bot.webapp import setup_menu_button
from app.core.config import settings
from app.services import payments

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("run")


async def run_bot() -> None:
    if not settings.BOT_TOKEN:
        logger.warning("BOT_TOKEN is empty: Telegram bot is disabled, web panel and Instagram still run.")
        return
    setup_dispatcher(dp)
    await setup_menu_button()
    while True:
        try:
            await bot.delete_webhook(drop_pending_updates=False)
            await dp.start_polling(bot, handle_signals=False)
            return
        except Exception as exc:  # noqa: BLE001 - keep the web server alive if Telegram fails
            logger.error("Bot polling stopped (%s); restarting in 10s", exc)
            await asyncio.sleep(10)


async def main() -> None:
    server = uvicorn.Server(uvicorn.Config(app, host=settings.HOST, port=settings.PORT, log_level="info"))
    await asyncio.gather(server.serve(), run_bot(), payments.poll_forever())


if __name__ == "__main__":
    asyncio.run(main())
