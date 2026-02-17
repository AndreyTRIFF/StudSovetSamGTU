# handlers/callback/creation.py
print("DEBUG: handlers/callback/creation.py успешно импортирован!")

from datetime import datetime

from telebot import types

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from bot_instance import bot
from config import logger, CHAIRMAN_IDS, FACULTY_ADMINS, ALL_FACULTIES
from database import create_event
from keyboards import get_cancel_markup, get_main_menu, can_create_event
from state_manager import state_manager
from utils import clear_event_creation_state

@bot.callback_query_handler(func=lambda call: call.data.startswith("fac_event_"))
def select_faculty_for_event(call):
    print("DEBUG: select_faculty_for_event СРАБОТАЛ!")
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    faculty = call.data.split("_")[2]

    creating = state_manager.get_creating_event(chat_id) or {}
    creating['faculty'] = faculty
    creating['event_type'] = 'faculty'
    state_manager.set_creating_event(chat_id, creating)

    state_manager.set_event_step(chat_id, 'quota')

    bot.edit_message_text(
        f"Факультетское мероприятие для **{faculty}**\n\n"
        "Введите квоту (количество команд/мест, 0 = без ограничения):",
        chat_id=chat_id,
        message_id=call.message.message_id,
        parse_mode='Markdown',
        reply_markup=get_cancel_markup()
    )


@bot.callback_query_handler(func=lambda call: call.data == "cancel_event_creation")
def handle_cancel_event_creation(call):
    print("DEBUG: handle_cancel_event_creation СРАБОТАЛ!")
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    clear_event_creation_state(chat_id)

    bot.edit_message_text(
        "Создание мероприятия отменено.",
        chat_id=chat_id,
        message_id=call.message.message_id
    )

    bot.send_message(
        chat_id,
        "Главное меню:",
        reply_markup=get_main_menu()
    )
@bot.callback_query_handler(func=lambda call: call.data == "create_event")
def start_create_event(call):
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    user_id = call.from_user.id

    if not can_create_event(user_id):
        bot.answer_callback_query(call.id, "У вас нет прав создавать мероприятия", show_alert=True)
        return

    state_manager.set_creating_event(chat_id, {'creator_id': user_id})
    state_manager.set_event_step(chat_id, 'type')

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🌐 Глобальное", callback_data="event_type_global"),
        types.InlineKeyboardButton("🏛 Факультетское", callback_data="event_type_faculty")
    )
    markup.add(types.InlineKeyboardButton("❌ Отмена", callback_data="cancel_event_creation"))

    bot.edit_message_text(
        "Выберите тип мероприятия:",
        chat_id=chat_id,
        message_id=call.message.message_id,
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data == "event_type_global")
def select_global_event(call):
    print("DEBUG: select_global_event СРАБОТАЛ!")
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    creating = state_manager.get_creating_event(chat_id) or {}
    creating['event_type'] = 'global'
    creating.pop('faculty', None)  # убираем факультет, если был
    state_manager.set_creating_event(chat_id, creating)

    state_manager.set_event_step(chat_id, 'quota')

    bot.edit_message_text(
        "Глобальное мероприятие.\n\n"
        "Введите квоту (количество мест, 0 = без ограничения):",
        chat_id=chat_id,
        message_id=call.message.message_id,
        reply_markup=get_cancel_markup()
    )


@bot.callback_query_handler(func=lambda call: call.data == "event_type_faculty")
def select_faculty_event(call):
    print("DEBUG: select_faculty_event СРАБОТАЛ!")
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    user_id = call.from_user.id

    admin_faculties = []
    if user_id in CHAIRMAN_IDS:
        admin_faculties = ALL_FACULTIES.copy()
    else:
        for fac, admins in FACULTY_ADMINS.items():
            if user_id in admins:
                admin_faculties.append(fac)

    if not admin_faculties:
        bot.answer_callback_query(call.id, "У вас нет прав на факультетские мероприятия", show_alert=True)
        return

    markup = types.InlineKeyboardMarkup(row_width=2)
    for fac in admin_faculties:
        markup.add(types.InlineKeyboardButton(fac, callback_data=f"fac_event_{fac}"))

    markup.add(types.InlineKeyboardButton("❌ Отмена", callback_data="cancel_event_creation"))

    bot.edit_message_text(
        "Выберите факультет для мероприятия:",
        chat_id=chat_id,
        message_id=call.message.message_id,
        reply_markup=markup
    )
# ────────────────────────────────────────────────
# Дальше идут текстовые шаги создания (обрабатываются в handlers/text.py)
# ────────────────────────────────────────────────

# Но для полноты картины — здесь можно добавить обработку callback'ов, если они появятся
# Например, если позже добавим выбор даты через календарь и т.d.