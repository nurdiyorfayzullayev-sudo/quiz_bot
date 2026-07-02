import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
import database as db
import user_handlers as user
import admin_handlers as admin

logging.basicConfig(level=logging.INFO)


async def main():
    if not BOT_TOKEN or BOT_TOKEN == "SHU_YERGA_TOKEN_YOZILMAYDI":
        raise ValueError("BOT_TOKEN sozlanmagan! Railway'da Environment Variables orqali kiriting.")

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(admin.router)
    dp.include_router(user.router)

    await db.init_db()
    logging.info("Baza tayyor. Bot ishga tushmoqda...")

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
