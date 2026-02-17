# main.py

import logging
import telebot
import threading

from bot_instance import bot
from config import TOKEN, logger, OWNER_ID
from database import init_db
from reminders import start_reminder_thread


# Импорт всех обработчиков (они регистрируют хендлеры автоматически при импорте)
import handlers.start
import handlers.registration
import handlers.text
import handlers.photo

# Callback-обработчики (разделены по подпапкам)
import handlers.callback.creation
import handlers.callback.entities
import handlers.callback.profile
import handlers.callback.admin
import handlers.callback.events
import handlers.callback.common

# Настройка логирования (уже частично в config.py, но можно уточнить)
logger.info("Бот запускается...")

def main():
    try:
        logger.info("Инициализация базы данных...")
        init_db()

        logger.info("Запуск потока напоминаний...") 
        start_reminder_thread(bot)

        logger.info("Polling запущен")
        bot.infinity_polling(
            timeout=10,
            long_polling_timeout=10
        )
    except Exception as e:
        logger.exception("Критическая ошибка при запуске бота")
        raise


if __name__ == '__main__':
    main()