"""Start the web server (admin panel + Instagram webhook) and the Telegram bots (shop, couriers) together."""

import asyncio
import logging

import uvicorn
from aiogram import Bot, Dispatcher

from app.api.main import app
from app.bot.courier import setup_courier_dispatcher
from app.bot.instance import bot, courier_bot, dp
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
    await poll(bot, dp)


async def run_courier_bot() -> None:
    if not settings.COURIER_BOT_TOKEN:
        logger.info("COURIER_BOT_TOKEN is empty: courier bot is disabled.")
        return
    courier_dp = Dispatcher()
    setup_courier_dispatcher(courier_dp)
    await poll(courier_bot, courier_dp)


async def poll(bot: Bot, dp: Dispatcher) -> None:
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
    await asyncio.gather(server.serve(), run_bot(), run_courier_bot(), payments.poll_forever())


if __name__ == "__main__":
    asyncio.run(main())
