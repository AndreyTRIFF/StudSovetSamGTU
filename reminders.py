# reminders.py
print("DEBUG: reminders.py успешно импортирован!")
import threading
import time
from datetime import datetime, timedelta

from config import logger
from database import get_db_connection


def send_reminders(bot):
    while True:
        try:
            now = datetime.now()

            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, title, date, time, place
                    FROM events
                    WHERE date >= ? AND date <= ?
                ''', (
                    now.strftime('%Y-%m-%d'),
                    (now + timedelta(days=2)).strftime('%Y-%m-%d')
                ))
                events = cursor.fetchall()

            for event in events:
                event_id, title, date_str, time_str, place = event

                if not time_str:
                    continue

                try:
                    event_dt = datetime.strptime(f"{date_str} {time_str}", '%Y-%m-%d %H:%M')
                except ValueError:
                    logger.warning(f"Неверный формат времени события {event_id}")
                    continue

                for hours in [24, 12, 1]:
                    remind_at = event_dt - timedelta(hours=hours)
                    if remind_at - timedelta(minutes=5) <= now <= remind_at + timedelta(minutes=5):
                        msg = (
                            f"🔔 Напоминание!\n\n"
                            f"Мероприятие **{title}** начнётся через **{hours} ч**\n"
                            f"Когда: {event_dt.strftime('%d.%m.%Y %H:%M')}\n"
                            f"Где: {place or 'не указано'}"
                        )

                        # Организатору
                        cursor.execute("SELECT creator_id FROM events WHERE id = ?", (event_id,))
                        creator_id = cursor.fetchone()['creator_id']
                        try:
                            bot.send_message(creator_id, msg, parse_mode='Markdown')
                        except Exception as e:
                            logger.error(f"Не удалось отправить организатору {creator_id}: {e}")

                        # Опционально — всем зарегистрированным
                        # cursor.execute("SELECT user_id FROM registrations WHERE event_id = ?", (event_id,))
                        # for row in cursor.fetchall():
                        #     try:
                        #         bot.send_message(row['user_id'], msg, parse_mode='Markdown')
                        #     except:
                        #         pass

        except Exception as e:
            logger.error(f"Ошибка в напоминаниях: {e}", exc_info=True)

        time.sleep(300)  # 5 минут


def start_reminder_thread(bot):
    thread = threading.Thread(target=send_reminders, args=(bot,), daemon=True)
    thread.start()
    logger.info("Поток напоминаний запущен")