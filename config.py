# config.py
print("DEBUG: config.py успешно импортирован!")
import os
from pathlib import Path
from dotenv import load_dotenv
import logging

load_dotenv()

# ────────────────────────────────────────────────
# Основные константы
# ────────────────────────────────────────────────

TOKEN = os.getenv("TOKEN")
if not TOKEN:
    raise ValueError("TOKEN не найден в переменных окружения или .env файле")

OWNER_ID = int(os.getenv("OWNER_ID", "0"))
CHAIRMAN_IDS = {OWNER_ID}

FACULTY_ADMINS = {
    'ИАИТ':         [OWNER_ID],
    'ИИЭГО':        [],
    'ИНГТ':         [],
    'ИТФ':          [],
    'ВБШ':          [1004034146],
    'ФАИД':         [],
    'ЭТФ':          [],
    'ФММТ':         [],
    'ФПГС':         [],
    'ФИСПОС':       [],
    'СТФ':          [],
    'ХТФ':          [],
    'Колледж':      [],
    'ТЭФ':          [],
    'СтудГородок':  [],
    'ТехЦентр':     [],
    'Онлайн цетр':  [],
    'Творческий центр':[],
    'Культ-масс центр':[],
    'Пресс центр':  [],
    'АСА':          []
}

# ────────────────────────────────────────────────
# Пути
# ────────────────────────────────────────────────

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "events.db"

# ────────────────────────────────────────────────
# Логирование
# ────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger("student_council_bot")

# config.py  (дополнение к уже существующему)

# Список всех возможных факультетов (для валидации и меню)
ALL_FACULTIES = list(FACULTY_ADMINS.keys())

# Дополнительные часто используемые константы
DATE_FORMAT_DB = '%Y-%m-%d'
DATE_FORMAT_USER = '%d-%m-%Y'
DATETIME_FORMAT = '%Y-%m-%d %H:%M'

# Текстовые шаблоны сообщений (можно вынести позже в отдельный файл strings.py)
MSG_GROUP_FORMAT_ERROR = "Группа должна быть в формате 4-ИАИТ-104\nПопробуй ещё раз:"
MSG_REG_PENDING = (
    "Ваша заявка отправлена на проверку администрации факультета.\n"
    "Ожидайте подтверждения (это может занять некоторое время)."
)
MSG_ADMIN_NEW_REG = (
    "Новый пользователь хочет зарегистрироваться:\n\n"
    "ФИО: {full_name}\n"
    "Курс: {course}\n"
    "Факультет: {faculty}\n\n"
    "Подтвердить или отклонить?"
)