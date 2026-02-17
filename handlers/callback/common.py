# handlers/callback/common.py
print("DEBUG: handlers/callback/common.py успешно импортирован!")

"""
Общие callback-действия + кнопки из меню "Больше"
"""

from telebot import types

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from bot_instance import bot
from config import logger
from keyboards import get_main_menu, get_back_button
from state_manager import state_manager
from utils import clear_event_creation_state
from database import get_buildings

# ==================== НАЗАД ====================
@bot.callback_query_handler(func=lambda call: call.data in [
    "back_to_main",
    "back_to_events",
    "back_to_faculties",
    "back_to_centers"
])
def handle_back_actions(call):
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    clear_event_creation_state(chat_id)
    state_manager.set_feedback_waiting(chat_id, False)
    state_manager.clear(chat_id, keys=[
        "registering_team",
        "editing_profile",
        "editing_profile_step",
        "editing_profile_data"
    ])

    try:
        bot.delete_message(chat_id, call.message.message_id)
    except Exception:
        pass

    bot.send_message(
        chat_id,
        "Возвращаемся в главное меню:",
        reply_markup=get_main_menu()
    )


# ==================== КНОПКИ ИЗ МЕНЮ "БОЛЬШЕ" ====================

@bot.callback_query_handler(func=lambda call: call.data == "about_us")
def handle_about_us(call):
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    bot.edit_message_text(
        "Студенческий совет СамГТУ — это команда активных студентов, которая организует мероприятия, "
        "решает студенческие вопросы и помогает всем учащимся.\n\n"
        "Хотите предложить идею или задать вопрос? Используйте кнопку «Обратная связь».",
        chat_id=chat_id,
        message_id=call.message.message_id,
        reply_markup=get_back_button()
    )


@bot.callback_query_handler(func=lambda call: call.data == "navigation")
def handle_navigation(call):
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    buildings_text = get_buildings()  # функция из database.py

    text = (
        "**Навигация по корпусам СамГТУ**\n\n"
        f"{buildings_text}\n\n"
    )

    markup = types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton("Назад", callback_data="back_to_main")
    )

    bot.edit_message_text(
        text,
        chat_id=chat_id,
        message_id=call.message.message_id,
        parse_mode='Markdown',
        reply_markup=markup
    )

    print("DEBUG: Навигация по корпусам показана")


@bot.callback_query_handler(func=lambda call: call.data == "feedback")
def handle_feedback(call):
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    state_manager.set_feedback_waiting(chat_id, True)

    markup = types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton("Отмена", callback_data="back_to_main")
    )

    bot.edit_message_text(
        "Напишите ваш отзыв, вопрос или предложение.\n\n"
        "Чтобы отменить — нажмите кнопку ниже или отправьте слово «отмена»",
        chat_id=chat_id,
        message_id=call.message.message_id,
        reply_markup=markup
    )


# ==================== ОТМЕНЫ ====================

@bot.callback_query_handler(func=lambda call: call.data == "cancel_event_creation")
def handle_cancel_event_creation(call):
    bot.answer_callback_query(call.id, "Создание отменено")
    chat_id = call.message.chat.id

    clear_event_creation_state(chat_id)

    bot.edit_message_text(
        "Создание мероприятия отменено.",
        chat_id=chat_id,
        message_id=call.message.message_id
    )

    bot.send_message(
        chat_id,
        "Вы вернулись в главное меню.",
        reply_markup=get_main_menu()
    )


@bot.callback_query_handler(func=lambda call: call.data == "cancel_team_reg")
def handle_cancel_team_registration(call):
    bot.answer_callback_query(call.id, "Регистрация команды отменена")
    chat_id = call.message.chat.id

    state_manager.clear(chat_id, keys=["registering_team"])

    bot.edit_message_text(
        "Регистрация команды отменена.",
        chat_id=chat_id,
        message_id=call.message.message_id
    )

    bot.send_message(chat_id, "Главное меню:", reply_markup=get_main_menu())


@bot.callback_query_handler(func=lambda call: call.data == "cancel_edit_profile")
def handle_cancel_edit_profile(call):
    bot.answer_callback_query(call.id, "Изменение отменено")
    chat_id = call.message.chat.id

    state_manager.clear(chat_id, keys=[
        "editing_profile",
        "editing_profile_step",
        "editing_profile_data"
    ])

    bot.edit_message_text(
        "Изменение данных отменено.",
        chat_id=chat_id,
        message_id=call.message.message_id,
        reply_markup=get_back_button()
    )


@bot.callback_query_handler(func=lambda call: call.data in ["dummy", "dummy_full"])
def handle_dummy(call):
    bot.answer_callback_query(
        call.id,
        "Это информационная кнопка",
        show_alert=False
    )