# handlers/start.py
print("DEBUG: handlers/start.py успешно импортирован!")
from telebot import types

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from bot_instance import bot
from config import logger, CHAIRMAN_IDS, FACULTY_ADMINS
from database import get_user_info
from keyboards import get_main_menu, get_start_markup
from state_manager import state_manager
from utils import clear_event_creation_state
from database import get_db_connection


@bot.message_handler(commands=['start'])
def cmd_start(message):
    chat_id = message.chat.id
    user_id = message.from_user.id

    # Очищаем любые старые состояния создания мероприятий / регистрации команды
    clear_event_creation_state(chat_id)

    # Проверка чёрного списка
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM blacklist WHERE user_id = ?", (user_id,))
        if cursor.fetchone():
            bot.send_message(chat_id, "Вы находитесь в чёрном списке и не можете использовать бота.")
            return

    user_data = get_user_info(user_id)

    if user_data:
        # Пользователь уже зарегистрирован
        bot.send_message(
            chat_id,
            f"С возвращением, {user_data['full_name']}!\nГруппа: {user_data['group_name']}",
            reply_markup=get_main_menu()
        )
    else:
        # Начинаем регистрацию
        state_manager.set_reg_step(chat_id, 'full_name')
        state_manager.set_reg_data(chat_id, {})

        bot.send_message(
            chat_id,
            "Привет! Чтобы пользоваться ботом, пожалуйста, представься.\n\n"
            "Напиши своё ФИО (как в зачётке):",
            reply_markup=types.ReplyKeyboardRemove()
        )