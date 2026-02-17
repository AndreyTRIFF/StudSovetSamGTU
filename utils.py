# utils.py
print("DEBUG: utils.py успешно импортирован!")
from datetime import datetime

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from bot_instance import bot
from keyboards import get_main_menu
from config import CHAIRMAN_IDS, FACULTY_ADMINS, logger
from state_manager import state_manager
from database import get_user_info, is_registered, get_event_by_id, get_current_count, get_db_connection, create_event


def clear_event_creation_state(chat_id: int):
    """Полная очистка состояния создания мероприятия"""
    state_manager.clear(chat_id, keys=[
        "creating_event",
        "event_creation_step",
        "registering_team"
    ])
    logger.info(f"Состояние создания мероприятия очищено для chat_id={chat_id}")

def is_team_captain(user_id, event_id):
    """
    Проверяет, является ли пользователь капитаном команды на данном мероприятии.
    Возвращает всегда кортеж: (является_капитаном: bool, название_команды: str | None)
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT team_name FROM teams 
            WHERE event_id = ? AND captain_id = ?
        ''', (event_id, user_id))
        row = cursor.fetchone()
        if row:
            return True, row['team_name']
        return False, None

def save_and_finish_event(chat_id: int, creating: dict):
    try:
        event_id = create_event(creating, creating['creator_id'])
        bot.send_message(
            chat_id,
            f"Мероприятие «{creating['title']}» успешно создано! 🎉\nID: {event_id}"
        )
        clear_event_creation_state(chat_id)
        bot.send_message(chat_id, "Главное меню:", reply_markup=get_main_menu())
    except Exception as e:
        logger.error(f"Ошибка при создании мероприятия: {e}", exc_info=True)
        bot.send_message(chat_id, "Не удалось создать мероприятие. Попробуйте позже.")
        # можно не очищать состояние, чтобы пользователь мог исправить

def get_current_count(event_id: int, event_type: str) -> int:
    """Возвращает текущее количество занятых мест/команд"""
    from database import get_db_connection

    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        if event_type == 'global':
            cursor.execute("SELECT COUNT(*) FROM registrations WHERE event_id = ?", (event_id,))
        else:  # faculty — считаем команды
            cursor.execute("SELECT COUNT(*) FROM teams WHERE event_id = ?", (event_id,))
        
        return cursor.fetchone()[0]


def delete_activist(user_id: int, deleter_id: int) -> tuple[bool, str]:
    """
    Удаляет пользователя из таблицы users, если deleter имеет право.
    Возвращает (успех, сообщение)
    """
    from database import get_db_connection

    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Получаем факультет удаляемого пользователя
        cursor.execute("SELECT faculty FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        if not row:
            return False, "Пользователь не найден в базе активистов"
        
        faculty = row['faculty']
        if not faculty:
            return False, "У пользователя не указан факультет"
        
        # Проверяем права удаляющего
        if deleter_id not in CHAIRMAN_IDS:
            if faculty not in FACULTY_ADMINS or deleter_id not in FACULTY_ADMINS[faculty]:
                return False, "У вас нет прав удалять активистов этого факультета"
        
        # Удаляем
        cursor.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        
        if deleted:
            try:
                from main import bot  # локальный импорт
                bot.send_message(
                    user_id,
                    "Ваш профиль в студенческом совете был удалён администратором факультета.\n"
                    "Если хотите продолжить участие — зарегистрируйтесь заново через /start"
                )
            except Exception:
                pass  # пользователь заблокировал бота и т.п.
            
            return True, f"Активист {user_id} успешно удалён из факультета {faculty}"
        
        return False, "Не удалось удалить (возможно уже удалён)"


def format_event_card(event: dict, user_id: int) -> tuple[str, bool, bool, bool]:
    """
    Формирует текст карточки мероприятия и флаги состояния пользователя
    
    Возвращает: (текст, is_registered, is_captain, is_full)
    """
    date_formatted = datetime.strptime(event['date'], '%Y-%m-%d').strftime('%d.%m.%Y')
    
    current = get_current_count(event['id'], event['event_type'])
    quota = event['quota']
    is_full = quota > 0 and current >= quota
    
    title_text = f"Выбрано: **{event['title']}** ({date_formatted})"
    
    if quota > 0:
        title_text += f"\n\nЗанято: **{current}/{quota}**"
        if is_full:
            title_text += " — КВОТА ЗАПОЛНЕНА ❌"
        else:
            title_text += f" (ещё {quota - current} мест)"
    else:
        title_text += "\n\nБез ограничения по количеству"
    
    # Здесь теперь безопасная распаковка, т.к. функция всегда возвращает кортеж
    is_cap, team_name = is_team_captain(user_id, event['id'])
    
    if is_cap:
        title_text += f"\nВы — капитан команды «{team_name}»"
    
    is_reg = is_registered(user_id, event['id'])
    
    return title_text, is_reg, is_cap, is_full