# handlers/text.py
print("DEBUG: text.py успешно импортирован!")

from datetime import datetime

from telebot import types

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from bot_instance import bot
from config import logger, CHAIRMAN_IDS, FACULTY_ADMINS, ALL_FACULTIES, OWNER_ID
from database import (
    get_upcoming_events,
    get_all_faculties,
    get_all_centers,
    get_buildings,
    get_db_connection,
    get_user_info,
    save_user_data,
    get_event_by_id,
    create_event
)
from keyboards import (
    get_faculties_menu,
    get_centers_menu,
    get_main_menu,
    get_about_menu,
    get_event_list_markup,
    get_cancel_markup
)
from state_manager import state_manager
from utils import clear_event_creation_state, save_and_finish_event


@bot.message_handler(content_types=['text'])
def handle_main_menu(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    text = message.text.strip()

    print(f"[DEBUG] Получено сообщение: '{text}' | chat_id={chat_id}")

    # ==================== 1. САМЫЙ ВЫСОКИЙ ПРИОРИТЕТ — РЕГИСТРАЦИЯ КОМАНДЫ ====================
    team_reg = state_manager.get_team_reg(chat_id)
    if team_reg:
        if 'team_name' not in team_reg:
            # Ввод названия команды
            team_name = text.strip()
            if not team_name:
                bot.send_message(chat_id, "Название команды не может быть пустым. Попробуйте снова:")
                return

            team_reg['team_name'] = team_name
            state_manager.set_team_reg(chat_id, team_reg)

            bot.send_message(
                chat_id,
                "Теперь отправьте список участников в формате:\n"
                "Иванов Иван Иванович 4-ИАИТ-104\n"
                "Петров Пётр Петрович 4-ИНГТ-201\n"
                "...\n\n(каждый участник на новой строке, ФИО + пробел + группа)"
            )
            return

        else:
            # Ввод списка участников
            lines = [line.strip() for line in text.split('\n') if line.strip()]

            participants = []
            for line in lines:
                parts = line.rsplit(' ', 1)
                if len(parts) != 2:
                    bot.send_message(chat_id, f"Неверный формат строки:\n{line}\nПример: Иванов Иван Иванович 4-ИАИТ-104")
                    return

                full_name = parts[0].strip()
                group_name = parts[1].strip()

                if '-' not in group_name or len(group_name.split('-')) != 3:
                    bot.send_message(chat_id, f"Неверный формат группы: {group_name}")
                    return

                participants.append((full_name, group_name))

            if not participants:
                bot.send_message(chat_id, "Не найдено ни одного участника в правильном формате.")
                return

            # Сохранение команды
            try:
                with get_db_connection() as conn:
                    cursor = conn.cursor()

                    cursor.execute('''
                        INSERT INTO teams (event_id, team_name, captain_id)
                        VALUES (?, ?, ?)
                    ''', (team_reg['event_id'], team_reg['team_name'], user_id))
                    team_id = cursor.lastrowid

                    captain_info = get_user_info(user_id)
                    captain_name = captain_info['full_name'] if captain_info else "Капитан"
                    captain_group = captain_info['group_name'] if captain_info else "неизвестно"

                    for fn, gr in participants:
                        if fn == captain_name and gr == captain_group:
                            continue
                        cursor.execute('''
                            INSERT OR IGNORE INTO team_members (team_id, user_id, full_name, group_name)
                            VALUES (?, ?, ?, ?)
                        ''', (team_id, None, fn, gr))

                    cursor.execute('''
                        INSERT OR IGNORE INTO team_members (team_id, user_id, full_name, group_name)
                        VALUES (?, ?, ?, ?)
                    ''', (team_id, user_id, captain_name, captain_group))

                    conn.commit()

                bot.send_message(
                    chat_id,
                    f"Команда **{team_reg['team_name']}** успешно зарегистрирована!\n"
                    f"Участников: {len(participants) + 1}"
                )

                # Уведомление организатору
                event = get_event_by_id(team_reg['event_id'])
                if event:
                    notify = (
                        f"Новая команда на '{event['title']}'\n"
                        f"Команда: {team_reg['team_name']}\n"
                        f"Капитан: ID {user_id}\n"
                        f"Участники:\n" + "\n".join([f"{fn} {gr}" for fn, gr in participants])
                    )
                    try:
                        bot.send_message(event['creator_id'], notify)
                    except:
                        pass

                state_manager.clear(chat_id, keys=["registering_team"])

            except Exception as e:
                logger.error(f"Ошибка регистрации команды: {e}", exc_info=True)
                bot.send_message(chat_id, "Ошибка при регистрации команды. Попробуйте позже.")

            return

    # ==================== 2. Обратная связь ====================
    if state_manager.is_feedback_waiting(chat_id):
        if text.lower() in ['/cancel', 'отмена', 'назад']:
            state_manager.set_feedback_waiting(chat_id, False)
            bot.send_message(
                chat_id,
                "Отправка отзыва отменена.",
                reply_markup=get_main_menu()
            )
            return

        username = message.from_user.username or "нет username"
        feedback_msg = (
            f"Обратная связь от пользователя {user_id} (@{username}):\n\n"
            f"{text}\n\n"
            f"Chat ID: {chat_id}\n"
            f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )

        try:
            bot.send_message(OWNER_ID, feedback_msg)
            bot.send_message(
                chat_id,
                "Спасибо за ваш отзыв или вопрос!\n"
                "Сообщение успешно отправлено администрации.",
                reply_markup=get_main_menu()
            )
        except Exception as e:
            logger.error(f"Ошибка отправки обратной связи: {e}")
            bot.send_message(
                chat_id,
                "Не удалось отправить сообщение. Попробуйте позже.",
                reply_markup=get_main_menu()
            )

        state_manager.set_feedback_waiting(chat_id, False)
        return

    # ==================== 3. Регистрация нового пользователя ====================
    reg_step = state_manager.get_reg_step(chat_id)
    if reg_step:
        from handlers.registration import process_registration_step
        process_registration_step(message)
        return
    
    # ==================== 5. Главное меню ====================
    if text == '👋 Поздороваться':
        bot.send_message(
            chat_id,
            '❓ Задайте интересующий вас вопрос',
            reply_markup=get_main_menu()
        )
        return

    elif text == 'Наши факультеты':
        bot.send_message(
            chat_id,
            'В нашем университете есть следующие факультеты. О каком хотите узнать?',
            reply_markup=get_faculties_menu()
        )
        return

    elif text == 'Наши центры':
        bot.send_message(
            chat_id,
            'Выберите центр, о котором хотите узнать больше:',
            reply_markup=get_centers_menu()
        )
        return

    elif text == 'Наши мероприятия':
        events = get_upcoming_events()
        markup = get_event_list_markup(events, user_id)

        msg = "Нет предстоящих мероприятий на ближайший месяц." if not events else "Мероприятия на ближайший месяц:"
        bot.send_message(chat_id, msg, reply_markup=markup)
        return

    elif text == 'Наши события':
        bot.send_message(
            chat_id,
            'Информация о наших событиях скоро появится!',
            reply_markup=get_main_menu()
        )
        return

    elif text == 'Больше':
        markup = get_about_menu()

        admin_faculties = []
        if user_id in CHAIRMAN_IDS:
            admin_faculties = ALL_FACULTIES.copy()
        else:
            for fac, admins in FACULTY_ADMINS.items():
                if user_id in admins:
                    admin_faculties.append(fac)

        if admin_faculties:
            markup.add(types.InlineKeyboardButton("Мои активисты", callback_data="my_activists"))

        bot.send_message(
            chat_id,
            'Дополнительная информация:',
            reply_markup=markup
        )
        return

    # ==================== 6. Создание мероприятия (текстовые шаги) ====================
    creating = state_manager.get_creating_event(chat_id)
    step = state_manager.get_event_step(chat_id)

    if creating and step:
        cancel_markup = get_cancel_markup()

        if step == 'quota':
            try:
                quota = int(text)
                if quota < 0:
                    raise ValueError
                creating['quota'] = quota
                state_manager.set_creating_event(chat_id, creating)
                state_manager.set_event_step(chat_id, 'date')
                bot.send_message(
                    chat_id,
                    "Введите дату мероприятия (ДД-ММ-ГГГГ):",
                    reply_markup=cancel_markup
                )
            except ValueError:
                bot.send_message(chat_id, "Введите положительное число или 0", reply_markup=cancel_markup)
            return

        elif step == 'date':
            try:
                dt = datetime.strptime(text, '%d-%m-%Y')
                date_str = dt.strftime('%Y-%m-%d')
                creating['date'] = date_str
                state_manager.set_event_step(chat_id, 'title')
                bot.send_message(chat_id, "Введите название мероприятия:", reply_markup=cancel_markup)
            except ValueError:
                bot.send_message(chat_id, "Неверный формат. Используйте ДД-ММ-ГГГГ", reply_markup=cancel_markup)
            return

        elif step == 'title':
            creating['title'] = text
            state_manager.set_event_step(chat_id, 'description')
            bot.send_message(chat_id, "Введите описание мероприятия:", reply_markup=cancel_markup)
            return

        elif step == 'description':
            creating['description'] = text
            state_manager.set_event_step(chat_id, 'place')
            bot.send_message(chat_id, "Введите место проведения:", reply_markup=cancel_markup)
            return

        elif step == 'place':
            creating['place'] = text
            state_manager.set_event_step(chat_id, 'time')
            bot.send_message(chat_id, "Введите время (например, 18:00):", reply_markup=cancel_markup)
            return

        elif step == 'time':
            creating['time'] = text
            state_manager.set_event_step(chat_id, 'poster')
            bot.send_message(
                chat_id,
                "Отправьте афишу мероприятия (фотографию).\n\n"
                "Если фотографии нет — напишите «нет фото» (или просто «нет»).",
                reply_markup=cancel_markup
            )
            return
        elif step == 'poster':
            text_lower = text.lower().strip()
            if text_lower in {'нет фото', 'нет', 'без фото', '-', 'no photo', 'no'}:
                creating['poster_file_id'] = None
                # переходим к сохранению мероприятия
                save_and_finish_event(chat_id, creating)
                return
            else:
                bot.send_message(
                    chat_id,
                    "Пожалуйста, отправьте фотографию или напишите «нет фото», если афиши нет.",
                    reply_markup=cancel_markup
                )
            return
    # ==================== 7. Если ничего не подошло ====================
    bot.send_message(
        chat_id,
        "Не понял команду. Выберите пункт меню ниже:",
        reply_markup=get_main_menu()
    )