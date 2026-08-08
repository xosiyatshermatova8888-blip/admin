import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import settings
from db.session import init_db
from handlers.admin import admin_router

logging.basicConfig(level=logging.INFO)


async def main() -> None:
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN env da ko'rsatilmagan! .env faylini tekshiring.")

    await init_db()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(admin_router)

    logging.info("Bot ishga tushdi. Adminlar: %s", settings.admin_ids)
    await dp.start_polling(bot)


if __name__ == "__main__":
    import asyncio

    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot to'xtatildi.")