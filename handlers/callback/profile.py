# handlers/callback/profile.py
print("DEBUG: handlers/callback/profile.py успешно импортирован!")
from telebot import types

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from bot_instance import bot
from config import logger, FACULTY_ADMINS
from database import get_user_info, save_user_data
from state_manager import state_manager
from keyboards import get_main_menu, get_back_button


@bot.callback_query_handler(func=lambda call: call.data == "my_profile")
def handle_my_profile(call):
    """
    Показывает текущие данные пользователя и кнопку "Изменить"
    """
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    user_id = call.from_user.id

    user_info = get_user_info(user_id)
    if not user_info:
        bot.edit_message_text(
            "Ваши данные ещё не заполнены или не подтверждены.",
            chat_id=chat_id,
            message_id=call.message.message_id,
            reply_markup=get_back_button()
        )
        return

    text = (
        f"**Ваши данные:**\n\n"
        f"ФИО: {user_info['full_name']}\n"
        f"Курс: {user_info['course']}\n"
        f"Факультет: {user_info['faculty']}\n"
        f"Группа: {user_info['group_name']}\n"
    )

    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("Изменить данные", callback_data="edit_profile"),
        types.InlineKeyboardButton("Назад", callback_data="back_to_main")
    )

    bot.edit_message_text(
        text,
        chat_id=chat_id,
        message_id=call.message.message_id,
        parse_mode='Markdown',
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data == "edit_profile")
def handle_edit_profile_start(call):
    """
    Начинает процесс редактирования профиля
    """
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    user_id = call.from_user.id

    user_info = get_user_info(user_id)
    if not user_info:
        bot.answer_callback_query(call.id, "Сначала заполните профиль", show_alert=True)
        return

    state_manager.set_editing_profile(chat_id, True)
    state_manager.set_edit_step(chat_id, 'full_name')
    state_manager.set_edit_data(chat_id, user_info.copy())

    markup = types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton("❌ Отмена", callback_data="cancel_edit_profile")
    )

    bot.edit_message_text(
        "Изменение профиля\n\n"
        "Введите новое ФИО (или отправьте пустое сообщение / нажмите Enter, чтобы оставить текущее):",
        chat_id=chat_id,
        message_id=call.message.message_id,
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data == "cancel_edit_profile")
def handle_cancel_edit_profile(call):
    """
    Отмена редактирования профиля
    """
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


@bot.callback_query_handler(func=lambda call: call.data.startswith("approve_profile_"))
def handle_approve_profile_change(call):
    """
    Админ подтверждает изменение данных пользователя
    """
    bot.answer_callback_query(call.id)
    try:
        target_user_id = int(call.data.split("_")[2])
    except:
        bot.answer_callback_query(call.id, "Ошибка в данных", show_alert=True)
        return

    pending = state_manager.pending_profile_changes.get(target_user_id)
    if not pending:
        bot.edit_message_text