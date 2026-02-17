# handlers/photo.py
print("DEBUG: handlers/photo.py успешно импортирован!")
from telebot import types

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from bot_instance import bot
from config import logger
from database import create_event
from keyboards import get_main_menu
from state_manager import state_manager
from utils import clear_event_creation_state, save_and_finish_event


@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    chat_id = message.chat.id
    user_id = message.from_user.id

    # Проверяем, находимся ли мы в процессе создания мероприятия и ждём афишу
    creating = state_manager.get_creating_event(chat_id)
    step = state_manager.get_event_step(chat_id)

    if not creating or step != 'poster':
        return  # это не наш случай → пропускаем

    creating = state_manager.get_creating_event(chat_id)
    if not creating:
        return

    file_id = message.photo[-1].file_id
    creating['poster_file_id'] = file_id

    # переходим к сохранению
    save_and_finish_event(chat_id, creating)

    try:
        # Берём самую большую фотографию из массива
        poster_file_id = message.photo[-1].file_id

        # Проверяем, что все обязательные поля уже заполнены
        required_keys = ['date', 'title', 'description', 'place', 'time']
        if not all(k in creating for k in required_keys):
            bot.send_message(
                chat_id,
                "Ошибка: не все данные мероприятия заполнены. Начните создание заново.",
                reply_markup=get_main_menu()
            )
            clear_event_creation_state(chat_id)
            return

        # Сохраняем мероприятие в базу
        create_event(
            data=creating,
            creator_id=creating['creator_id']
        )

        bot.send_message(
            chat_id,
            "Мероприятие успешно создано и сохранено!",
            reply_markup=get_main_menu()
        )

        # Полная очистка состояния
        clear_event_creation_state(chat_id)

    except Exception as e:
        logger.error(f"Ошибка при сохранении мероприятия с фото: {e}", exc_info=True)
        bot.send_message(
            chat_id,
            f"Произошла ошибка при создании мероприятия: {str(e)}",
            reply_markup=get_main_menu()
        )
        clear_event_creation_state(chat_id)