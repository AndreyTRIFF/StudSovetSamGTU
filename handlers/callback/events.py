# handlers/callback/events.py
print("DEBUG: handlers/callback/events.py успешно импортирован!")

from datetime import datetime

from telebot import types

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from bot_instance import bot
from config import logger, CHAIRMAN_IDS
from database import (
    get_event_by_id,
    is_registered,
    register_user,
    unregister_user,
    get_current_count,
    get_db_connection,
    get_user_info,
    is_participant_in_event
)
from keyboards import get_back_button, get_main_menu, get_cancel_markup
from state_manager import state_manager
from utils import (
    is_team_captain,
    format_event_card,
    clear_event_creation_state
)


@bot.callback_query_handler(func=lambda call: call.data.startswith("event_"))
def handle_event_detail(call):
    """
    Показ карточки мероприятия при выборе из списка
    """
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    user_id = call.from_user.id

    try:
        event_id = int(call.data.split("_")[1])
    except:
        bot.answer_callback_query(call.id, "Ошибка в данных мероприятия", show_alert=True)
        return

    event = get_event_by_id(event_id)
    if not event:
        bot.answer_callback_query(call.id, "Мероприятие не найдено", show_alert=True)
        return

    text, is_reg, is_cap, is_full = format_event_card(event, user_id)

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("Подробнее", callback_data=f"details_{event_id}"))

    if event['event_type'] == 'global':
        if is_full:
            markup.add(types.InlineKeyboardButton("❌ Квота заполнена", callback_data="dummy_full"))
        elif is_reg:
            markup.add(types.InlineKeyboardButton("Отменить запись", callback_data=f"unregister_{event_id}"))
        else:
            markup.add(types.InlineKeyboardButton("Записаться", callback_data=f"register_{event_id}"))
    else:  # faculty
        is_cap, team_name = is_team_captain(user_id, event_id)

        if is_cap:
            markup.add(types.InlineKeyboardButton(
                f"Отменить команду «{team_name}»",
                callback_data=f"cancel_team_{event_id}"
            ))
        elif is_full:
            markup.add(types.InlineKeyboardButton("❌ Квота заполнена", callback_data="dummy_full"))
        elif is_participant_in_event(user_id, event_id):
            markup.add(types.InlineKeyboardButton("Вы уже в команде", callback_data="dummy"))
        else:
            markup.add(types.InlineKeyboardButton("Записаться (командой)", callback_data=f"register_{event_id}"))

    if user_id == event['creator_id']:
        markup.add(types.InlineKeyboardButton("❌ Отменить мероприятие", callback_data=f"cancel_event_{event_id}"))

    markup.add(types.InlineKeyboardButton("Назад", callback_data="back_to_events"))

    bot.edit_message_text(
        text,
        chat_id=chat_id,
        message_id=call.message.message_id,
        parse_mode='Markdown',
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("details_"))
def handle_event_details(call):
    """
    Показ подробной информации о мероприятии + афиша
    """
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    try:
        event_id = int(call.data.split("_")[1])
    except:
        return

    event = get_event_by_id(event_id)
    if not event:
        return

    text = (
        f"**{event['title']}**\n\n"
        f"Описание: {event.get('description', '—')}\n"
        f"Дата: {datetime.strptime(event['date'], '%Y-%m-%d').strftime('%d.%m.%Y')}\n"
        f"Время: {event.get('time', '—')}\n"
        f"Место: {event.get('place', '—')}\n"
        f"Квота: {event['quota'] if event['quota'] > 0 else 'без ограничения'}"
    )

    bot.edit_message_text(
        text,
        chat_id=chat_id,
        message_id=call.message.message_id,
        parse_mode='Markdown',
        reply_markup=get_back_button()
    )

    if event.get('poster_file_id'):
        try:
            bot.send_photo(chat_id, event['poster_file_id'], caption="Афиша мероприятия")
        except Exception as e:
            logger.warning(f"Не удалось отправить афишу мероприятия {event_id}: {e}")


@bot.callback_query_handler(func=lambda call: call.data.startswith("register_"))
def handle_register(call):
    """
    Регистрация на мероприятие (глобальное или командой на факультетское)
    """
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    user_id = call.from_user.id

    try:
        event_id = int(call.data.split("_")[1])
    except:
        bot.answer_callback_query(call.id, "Ошибка в данных", show_alert=True)
        return

    event = get_event_by_id(event_id)
    if not event:
        bot.answer_callback_query(call.id, "Мероприятие не найдено", show_alert=True)
        return

    current = get_current_count(event_id, event['event_type'])
    is_full = event['quota'] > 0 and current >= event['quota']

    if is_full:
        bot.answer_callback_query(call.id, "Квота заполнена", show_alert=True)
        return

    if event['event_type'] == 'global':
        registered = register_user(user_id, event_id)

        if registered:
            bot.answer_callback_query(call.id, "Вы успешно записаны!")

            user_info = get_user_info(user_id)
            if user_info:
                bot.send_message(
                    event['creator_id'],
                    f"Новый участник на '{event['title']}'\n"
                    f"ФИО: {user_info['full_name']}\nГруппа: {user_info['group_name']}"
                )
        else:
            bot.answer_callback_query(call.id, "Вы уже зарегистрированы", show_alert=True)

    else:  # faculty
        is_cap, team_name = is_team_captain(user_id, event_id)
        if is_cap:
            bot.answer_callback_query(call.id, "Вы уже капитан команды", show_alert=True)
            return

        if is_participant_in_event(user_id, event_id):
            bot.answer_callback_query(call.id, "Вы уже в команде", show_alert=True)
            return

        # Начинаем регистрацию команды
        state_manager.set_team_reg(chat_id, {'event_id': event_id})
        bot.edit_message_text(
            "Регистрация команды на мероприятие\n\n"
            "Шаг 1: Введите название команды:",
            chat_id=chat_id,
            message_id=call.message.message_id,
            reply_markup=get_cancel_markup()
        )
        return

    # Обновляем карточку после регистрации
    text, is_reg, is_cap, is_full = format_event_card(event, user_id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("Подробнее", callback_data=f"details_{event_id}"))

    if event['event_type'] == 'global':
        if is_reg:
            markup.add(types.InlineKeyboardButton("Отменить запись", callback_data=f"unregister_{event_id}"))
    else:
        if is_cap:
            markup.add(types.InlineKeyboardButton(
                f"Отменить команду «{team_name}»",
                callback_data=f"cancel_team_{event_id}"
            ))
        elif is_full:
            markup.add(types.InlineKeyboardButton("❌ Квота заполнена", callback_data="dummy_full"))
        elif is_participant_in_event(user_id, event_id):
            markup.add(types.InlineKeyboardButton("Вы в команде", callback_data="dummy"))
        else:
            markup.add(types.InlineKeyboardButton("Записаться (командой)", callback_data=f"register_{event_id}"))

    if user_id == event['creator_id']:
        markup.add(types.InlineKeyboardButton("❌ Отменить мероприятие", callback_data=f"cancel_event_{event_id}"))

    markup.add(types.InlineKeyboardButton("Назад", callback_data="back_to_events"))

    bot.edit_message_text(
        text,
        chat_id=chat_id,
        message_id=call.message.message_id,
        parse_mode='Markdown',
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("unregister_"))
def handle_unregister(call):
    """
    Отмена регистрации на глобальное мероприятие
    """
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    user_id = call.from_user.id

    try:
        event_id = int(call.data.split("_")[1])
    except:
        bot.answer_callback_query(call.id, "Ошибка в данных", show_alert=True)
        return

    event = get_event_by_id(event_id)
    if not event:
        bot.answer_callback_query(call.id, "Мероприятие не найдено", show_alert=True)
        return

    was_registered = unregister_user(user_id, event_id)

    if was_registered:
        bot.answer_callback_query(call.id, "Запись отменена!")

        user_info = get_user_info(user_id)
        if user_info:
            bot.send_message(
                event['creator_id'],
                f"Участник отменил запись на '{event['title']}'\n"
                f"ФИО: {user_info['full_name']}\nГруппа: {user_info['group_name']}"
            )
    else:
        bot.answer_callback_query(call.id, "Вы не были записаны", show_alert=True)

    # Обновляем карточку
    text, is_reg, is_cap, is_full = format_event_card(event, user_id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("Подробнее", callback_data=f"details_{event_id}"))
    if is_reg:
        markup.add(types.InlineKeyboardButton("Отменить запись", callback_data=f"unregister_{event_id}"))
    markup.add(types.InlineKeyboardButton("Назад", callback_data="back_to_events"))

    bot.edit_message_text(
        text,
        chat_id=chat_id,
        message_id=call.message.message_id,
        parse_mode='Markdown',
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cancel_team_"))
def handle_cancel_team(call):
    """
    Капитан отменяет регистрацию своей команды
    """
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    user_id = call.from_user.id

    try:
        event_id = int(call.data.split("_")[2])
    except:
        bot.answer_callback_query(call.id, "Ошибка в данных", show_alert=True)
        return

    event = get_event_by_id(event_id)
    if not event:
        bot.answer_callback_query(call.id, "Мероприятие не найдено", show_alert=True)
        return

    is_cap, team_name = is_team_captain(user_id, event_id)
    if not is_cap:
        bot.answer_callback_query(call.id, "Вы не капитан этой команды", show_alert=True)
        return

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            DELETE FROM team_members 
            WHERE team_id IN (SELECT id FROM teams WHERE event_id = ? AND captain_id = ?)
        """, (event_id, user_id))
        cursor.execute("""
            DELETE FROM teams 
            WHERE event_id = ? AND captain_id = ?
        """, (event_id, user_id))
        cursor.execute("DELETE FROM registrations WHERE event_id = ? AND user_id = ?", (event_id, user_id))
        conn.commit()

    notify_text = (
        f"❌ КОМАНДА ОТКАЗАЛАСЬ ОТ УЧАСТИЯ\n"
        f"Мероприятие: {event['title']}\n"
        f"Команда: {team_name}\n"
        f"Капитан: ID {user_id}"
    )
    try:
        bot.send_message(event['creator_id'], notify_text)
    except Exception as e:
        logger.error(f"Не удалось уведомить организатора: {e}")

    bot.answer_callback_query(call.id, "Команда снята с регистрации")
    bot.edit_message_text(
        "Команда успешно отменена.",
        chat_id=chat_id,
        message_id=call.message.message_id
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cancel_event_"))
def handle_cancel_event(call):
    """
    Организатор отменяет всё мероприятие
    """
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    user_id = call.from_user.id

    try:
        event_id = int(call.data.split("_")[2])
    except:
        bot.answer_callback_query(call.id, "Ошибка", show_alert=True)
        return

    event = get_event_by_id(event_id)
    if not event or user_id != event['creator_id']:
        bot.answer_callback_query(call.id, "Это не ваше мероприятие", show_alert=True)
        return

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM registrations WHERE event_id = ?", (event_id,))
        participants = [r['user_id'] for r in cursor.fetchall()]

        # Удаляем мероприятие и связанные записи
        cursor.execute("DELETE FROM events WHERE id = ?", (event_id,))
        cursor.execute("DELETE FROM registrations WHERE event_id = ?", (event_id,))
        cursor.execute("DELETE FROM teams WHERE event_id = ?", (event_id,))
        cursor.execute("DELETE FROM team_members WHERE team_id IN (SELECT id FROM teams WHERE event_id = ?)", (event_id,))
        conn.commit()

    cancel_msg = (
        f"Мероприятие '{event['title']}' отменено организатором.\n"
        f"Дата: {event['date']}, Время: {event.get('time', '—')}, Место: {event.get('place', '—')}"
    )

    for uid in participants:
        try:
            bot.send_message(uid, cancel_msg)
        except:
            pass

    bot.answer_callback_query(call.id, "Мероприятие отменено и участники уведомлены")
    bot.edit_message_text(
        f"Мероприятие '{event['title']}' отменено.",
        chat_id=chat_id,
        message_id=call.message.message_id
    )