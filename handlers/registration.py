# handlers/registration.py

from telebot import types

from bot_instance import bot
from config import logger, FACULTY_ADMINS, CHAIRMAN_IDS
from database import save_user_data, get_db_connection
from state_manager import state_manager
from keyboards import get_main_menu


def process_registration_step(message):
    """
    Эта функция вызывается из text.py, когда пользователь находится в состоянии регистрации.
    Раньше здесь был отдельный message_handler, но он конфликтовал с главным меню.
    """
    chat_id = message.chat.id
    user_id = message.from_user.id
    text = message.text.strip()

    reg_step = state_manager.get_reg_step(chat_id)
    if not reg_step:
        return  # Не в состоянии регистрации — ничего не делаем

    reg_data = state_manager.get_reg_data(chat_id) or {}

    if reg_step == 'full_name':
        reg_data['full_name'] = text
        state_manager.set_reg_step(chat_id, 'course')
        state_manager.set_reg_data(chat_id, reg_data)

        bot.send_message(chat_id, "Отлично! Теперь укажи свой курс (1, 2, 3, 4, магистратура и т.д.)")
        return

    elif reg_step == 'course':
        reg_data['course'] = text
        state_manager.set_reg_step(chat_id, 'faculty')
        state_manager.set_reg_data(chat_id, reg_data)

        bot.send_message(chat_id, "Укажи факультет (например: ИАИТ, ВБШ, ИИЭГО и т.д.), центр(Техцентр, Творческий центр и т.д.) или АСА")
        return

    elif reg_step == 'faculty':
        faculty = text.strip()
        reg_data['faculty'] = faculty

        is_global_admin = user_id in CHAIRMAN_IDS
        is_faculty_admin = faculty in FACULTY_ADMINS and user_id in FACULTY_ADMINS[faculty]

        state_manager.set_reg_data(chat_id, reg_data)

        if is_global_admin or is_faculty_admin:
            state_manager.set_reg_step(chat_id, 'group')
            bot.send_message(
                chat_id,
                f"Привет, администратор!\n"
                "Регистрация без ожидания подтверждения.\n"
                "Теперь укажи номер группы в формате: 4-ИАИТ-104"
            )
            return

        # Обычный пользователь → отправляем на модерацию
        if faculty not in FACULTY_ADMINS or not FACULTY_ADMINS[faculty]:
            bot.send_message(chat_id, "Для этого факультета пока нет администраторов. Регистрация невозможна.")
            state_manager.clear(chat_id, keys=["registration_step", "registration_data"])
            return

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO pending_registrations
                (chat_id, user_id, full_name, course, faculty)
                VALUES (?, ?, ?, ?, ?)
            ''', (chat_id, user_id, reg_data['full_name'], reg_data['course'], faculty))
            conn.commit()

        # Уведомляем админов факультета
        for admin_id in FACULTY_ADMINS[faculty]:
            try:
                markup = types.InlineKeyboardMarkup()
                markup.add(
                    types.InlineKeyboardButton("✅ Подтвердить", callback_data=f"approve_reg_{user_id}"),
                    types.InlineKeyboardButton("❌ Отклонить", callback_data=f"reject_reg_{user_id}")
                )
                bot.send_message(
                    admin_id,
                    f"Новый пользователь хочет зарегистрироваться:\n\n"
                    f"ФИО: {reg_data['full_name']}\n"
                    f"Курс: {reg_data['course']}\n"
                    f"Факультет: {faculty}\n\n"
                    "Подтвердить или отклонить?",
                    reply_markup=markup
                )
            except Exception as e:
                logger.error(f"Не удалось уведомить админа {admin_id}: {e}")

        bot.send_message(
            chat_id,
            "Ваша заявка отправлена на проверку администрации факультета.\n"
            "Ожидайте подтверждения (это может занять некоторое время)."
        )

        state_manager.set_reg_step(chat_id, 'waiting_approval')
        return

    elif reg_step == 'group':
        group = text.strip()
        if '-' not in group or len(group.split('-')) != 3:
            bot.send_message(chat_id, "Группа должна быть в формате 4-ИАИТ-104\nПопробуй ещё раз:")
            return

        reg_data['group_name'] = group

        save_user_data(user_id, reg_data)

        # Полностью очищаем состояние регистрации
        state_manager.clear(chat_id, keys=["registration_step", "registration_data"])

        bot.send_message(
            chat_id,
            f"Спасибо, {reg_data['full_name']}!\n"
            f"Ты указал: {reg_data['course']} курс, {reg_data['faculty']}, группа {group}\n\n"
            "Теперь можешь пользоваться ботом :)",
            reply_markup=get_main_menu()
        )