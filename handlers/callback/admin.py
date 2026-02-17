# handlers/callback/admin.py
print("DEBUG: handlers/callback/admin.py успешно импортирован!")
"""
Админские действия:
- просмотр и удаление активистов («Мои активисты»)
- подтверждение/отклонение заявок на регистрацию (approve_reg_ / reject_reg_)
"""

from telebot import types

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from bot_instance import bot
from config import logger, CHAIRMAN_IDS, FACULTY_ADMINS, ALL_FACULTIES
from database import get_faculty_activists, get_db_connection
from keyboards import get_back_button, get_main_menu
from utils import delete_activist


@bot.callback_query_handler(func=lambda call: call.data == "my_activists")
def handle_my_activists(call):
    """
    Показывает список факультетов для админов или сразу список активистов (если один факультет)
    """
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
        bot.edit_message_text(
            "У вас нет прав просматривать списки активистов.",
            chat_id=chat_id,
            message_id=call.message.message_id,
            reply_markup=get_back_button()
        )
        return

    if len(admin_faculties) == 1:
        # Один факультет — сразу показываем список
        faculty = admin_faculties[0]
        show_activists_list(chat_id, faculty, call.message.message_id)
    else:
        # Несколько факультетов — выбор
        markup = types.InlineKeyboardMarkup(row_width=1)
        for fac in admin_faculties:
            markup.add(types.InlineKeyboardButton(fac, callback_data=f"activists_{fac}"))
        markup.add(types.InlineKeyboardButton("Назад", callback_data="back_to_main"))

        bot.edit_message_text(
            "Выберите факультет, чей список активистов хотите посмотреть:",
            chat_id=chat_id,
            message_id=call.message.message_id,
            reply_markup=markup
        )


def show_activists_list(chat_id: int, faculty: str, message_id: int):
    """
    Вспомогательная функция — показывает список активистов факультета
    """
    activists = get_faculty_activists(faculty)

    if not activists:
        text = f"На факультете **{faculty}** пока нет подтверждённых активистов."
    else:
        text = f"Активисты факультета **{faculty}** ({len(activists)} чел.)\n\n"
        for i, act in enumerate(activists, 1):
            text += f"{i}. {act['full_name']} • {act['course']} курс • {act['group_name']}\n"
            text += f"   Telegram ID: {act['user_id']}\n\n"

    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton("Назад", callback_data="my_activists"))

    bot.edit_message_text(
        text + "\n\nЧтобы **удалить** активиста — просто ответьте на это сообщение номером из списка (1, 2, 3...)",
        chat_id=chat_id,
        message_id=message_id,
        parse_mode='Markdown',
        reply_markup=markup
    )

    # Регистрируем обработчик следующего текстового сообщения для удаления
    # (это делается один раз, но можно улучшить — использовать force_reply или отдельное состояние)
    bot.register_next_step_handler_by_chat_id(
        chat_id,
        lambda msg: process_delete_activist_number(msg, faculty, activists)
    )


def process_delete_activist_number(message, faculty: str, activists: list):
    """
    Обработка номера активиста для удаления
    """
    chat_id = message.chat.id
    text = message.text.strip()

    try:
        num = int(text)
        if num < 1 or num > len(activists):
            bot.send_message(chat_id, f"Введите число от 1 до {len(activists)}")
            # Повторно регистрируем тот же обработчик
            bot.register_next_step_handler_by_chat_id(
                chat_id,
                lambda m: process_delete_activist_number(m, faculty, activists)
            )
            return

        target = activists[num - 1]
        target_id = target['user_id']

        success, msg = delete_activist(target_id, message.from_user.id)

        if success:
            bot.send_message(chat_id, f"✅ {msg}\n\nСписок обновлён.")
        else:
            bot.send_message(chat_id, f"❌ {msg}")

        # Показываем обновлённый список
        show_activists_list(chat_id, faculty, message.message_id - 1)  # или отправить новое сообщение

    except ValueError:
        bot.send_message(chat_id, "Пожалуйста, введите только номер (цифру)")
        bot.register_next_step_handler_by_chat_id(
            chat_id,
            lambda m: process_delete_activist_number(m, faculty, activists)
        )


@bot.callback_query_handler(func=lambda call: call.data.startswith("activists_"))
def handle_select_faculty_activists(call):
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    faculty = call.data.split("_", 1)[1]

    # Проверка прав
    user_id = call.from_user.id
    if faculty not in FACULTY_ADMINS and user_id not in CHAIRMAN_IDS:
        bot.answer_callback_query(call.id, "Нет доступа к этому факультету", show_alert=True)
        return

    show_activists_list(chat_id, faculty, call.message.message_id)