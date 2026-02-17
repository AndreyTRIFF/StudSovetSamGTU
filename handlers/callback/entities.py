# handlers/callback/entities.py
print("DEBUG: handlers/callback/entities.py успешно импортирован!")

from telebot import types

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from bot_instance import bot
from config import logger
from database import get_entity, get_buildings
from keyboards import get_back_button, get_faculties_menu, get_centers_menu

print("DEBUG: Регистрирую обработчик faculty_...")

@bot.callback_query_handler(func=lambda call: call.data.startswith("faculty_"))
def handle_faculty_detail(call):
    
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    slug = call.data.split("_", 1)[1]

    entity = get_entity('faculty', slug)

    if not entity:
        bot.edit_message_text(
            "Факультет не найден или неактивен.",
            chat_id=chat_id,
            message_id=call.message.message_id,
            reply_markup=get_back_button()
        )
        return

    text = f"**{entity['title']}**\n\n"
    if entity.get('chair'):
        text += f"Председатель: {entity['chair']}\n"
    if entity.get('deputy'):
        text += f"Заместитель: {entity['deputy']}\n"
    if entity.get('deputy1'):
        text += f"Второй заместитель: {entity['deputy1']}\n"
    if entity.get('description'):
        text += f"\n{entity['description']}"

    markup = types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton("Назад", callback_data="back_to_faculties")
    )

    bot.edit_message_text(
        text,
        chat_id=chat_id,
        message_id=call.message.message_id,
        parse_mode='Markdown',
        reply_markup=markup
    )

    # Фото
    media = []
    if entity.get('chair_photo'):
        media.append(types.InputMediaPhoto(entity['chair_photo'], caption=f"Председатель: {entity['chair']}"))
    if entity.get('deputy_photo'):
        media.append(types.InputMediaPhoto(entity['deputy_photo'], caption=f"Заместитель: {entity['deputy']}"))
    if entity.get('deputy1_photo'):
        media.append(types.InputMediaPhoto(entity['deputy1_photo'], caption=f"Второй зам.: {entity['deputy1']}"))

    if media:
        try:
            bot.send_media_group(chat_id, media)
        except Exception as e:
            logger.warning(f"Ошибка отправки фото факультета {slug}: {e}")


@bot.callback_query_handler(func=lambda call: call.data.startswith("center_"))
def handle_center_detail(call):
    
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    slug = call.data.split("_", 1)[1]

    entity = get_entity('center', slug)

    if not entity:
        bot.edit_message_text(
            "Центр не найден или неактивен.",
            chat_id=chat_id,
            message_id=call.message.message_id,
            reply_markup=get_back_button()
        )
        return

    text = f"**{entity['title']}**\n\n"
    if entity.get('chair'):
        text += f"Руководитель: {entity['chair']}\n"
    if entity.get('deputy'):
        text += f"Заместитель: {entity['deputy']}\n"
    if entity.get('deputy1'):
        text += f"Второй заместитель: {entity['deputy1']}\n"
    if entity.get('description'):
        text += f"\n{entity['description']}"

    markup = types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton("Назад", callback_data="back_to_centers")
    )

    bot.edit_message_text(
        text,
        chat_id=chat_id,
        message_id=call.message.message_id,
        parse_mode='Markdown',
        reply_markup=markup
    )

    # Фото аналогично
    media = []
    if entity.get('chair_photo'):
        media.append(types.InputMediaPhoto(entity['chair_photo'], caption=f"Руководитель: {entity['chair']}"))
    # добавь deputy и deputy1 если есть

    if media:
        try:
            bot.send_media_group(chat_id, media)
        except Exception as e:
            logger.warning(f"Ошибка отправки фото центра {slug}: {e}")