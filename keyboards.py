# keyboards.py
print("DEBUG: keyboards.py успешно импортирован!")
from telebot import types
from datetime import datetime  # ← импортируй класс datetime

from config import ALL_FACULTIES
from database import get_all_faculties, get_all_centers
from database import can_create_event


def get_main_menu():
    """Главное меню (ReplyKeyboardMarkup)"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton('Наши факультеты'),
        types.KeyboardButton('Наши мероприятия'),
        types.KeyboardButton('Наши события'),
        types.KeyboardButton('Наши центры'),
        types.KeyboardButton('Больше')
    )
    return markup


def get_start_markup():
    """Клавиатура после /start для незарегистрированных"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("👋 Поздороваться"))
    return markup


def get_faculties_menu():
    """Inline-меню со списком факультетов"""
    faculties = get_all_faculties()
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    for fac in faculties:
        markup.add(types.InlineKeyboardButton(
            fac['title'],
            callback_data=f"faculty_{fac['slug']}"
        ))
    
    markup.add(types.InlineKeyboardButton("Назад", callback_data="back_to_main"))
    return markup


def get_centers_menu():
    """Inline-меню со списком центров"""
    centers = get_all_centers()
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    for center in centers:
        markup.add(types.InlineKeyboardButton(
            center['title'],
            callback_data=f"center_{center['slug']}"
        ))
    
    markup.add(types.InlineKeyboardButton("Назад", callback_data="back_to_main"))
    return markup


def get_back_button():
    """Простая кнопка Назад"""
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Назад", callback_data="back_to_main"))
    return markup


def get_about_menu():
    """Меню раздела "Больше" (О нас, Навигация и т.д.)"""
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("О нас", callback_data="about_us"),
        types.InlineKeyboardButton("Навигация", callback_data="navigation"),
        types.InlineKeyboardButton("Обратная связь", callback_data="feedback"),
        types.InlineKeyboardButton("Мои данные", callback_data="my_profile")
    )
    return markup


def get_event_list_markup(events, user_id):
    """Список предстоящих мероприятий с кнопкой создания (для админа)"""
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    for event in events:
        date_str = event['date']
        date_formatted = datetime.strptime(date_str, '%Y-%m-%d').strftime('%d.%m.%Y')
        markup.add(types.InlineKeyboardButton(
            f"{event['title']} ({date_formatted})",
            callback_data=f"event_{event['id']}"
        ))
    
    # Кнопка создания только для председателя
    if can_create_event(user_id):
        markup.add(types.InlineKeyboardButton("Создать мероприятие", callback_data="create_event"))
    
    return markup


def get_cancel_markup():
    """Кнопка отмены в процессе создания/ввода"""
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("❌ Отмена", callback_data="cancel_event_creation"))
    return markup