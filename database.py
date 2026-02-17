# database.py
print("DEBUG: database.py успешно импортирован!")
import sqlite3
from datetime import datetime, timedelta

from config import DB_FILE, logger, ALL_FACULTIES, CHAIRMAN_IDS, FACULTY_ADMINS


def get_db_connection():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    logger.info(f"Проверяем/создаём структуру базы данных: {DB_FILE}")

    with get_db_connection() as conn:
        cursor = conn.cursor()

        # events
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                title           TEXT NOT NULL,
                description     TEXT,
                date            TEXT NOT NULL,
                time            TEXT,
                place           TEXT,
                poster_file_id  TEXT,
                quota           INTEGER DEFAULT 0,
                event_type      TEXT DEFAULT 'global',
                faculty         TEXT,
                creator_id      INTEGER NOT NULL,
                created_at      TEXT DEFAULT (datetime('now'))
            )
        ''')

        # Проверяем наличие колонок и добавляем при необходимости
        columns = {row[1] for row in cursor.execute("PRAGMA table_info(events)").fetchall()}
        if 'time' not in columns:
            cursor.execute("ALTER TABLE events ADD COLUMN time TEXT")
        if 'quota' not in columns:
            cursor.execute("ALTER TABLE events ADD COLUMN quota INTEGER DEFAULT 0")
        if 'event_type' not in columns:
            cursor.execute("ALTER TABLE events ADD COLUMN event_type TEXT DEFAULT 'global'")
        if 'faculty' not in columns:
            cursor.execute("ALTER TABLE events ADD COLUMN faculty TEXT")
        if 'created_at' not in columns:
            cursor.execute("ALTER TABLE events ADD COLUMN created_at TEXT DEFAULT (datetime('now'))")

        # registrations
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS registrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                UNIQUE(event_id, user_id)
            )
        ''')

        # users
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                full_name TEXT,
                course TEXT,
                faculty TEXT,
                group_name TEXT
            )
        ''')

        # pending_registrations
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS pending_registrations (
                chat_id         INTEGER PRIMARY KEY,
                user_id         INTEGER NOT NULL,
                full_name       TEXT,
                course          TEXT,
                faculty         TEXT,
                timestamp       TEXT DEFAULT (datetime('now'))
            )
        ''')

        # blacklist
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS blacklist (
                user_id INTEGER PRIMARY KEY,
                reason  TEXT,
                banned_at TEXT DEFAULT (datetime('now'))
            )
        ''')

        # teams
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS teams (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id        INTEGER NOT NULL,
                team_name       TEXT NOT NULL,
                captain_id      INTEGER NOT NULL,
                created_at      TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (event_id) REFERENCES events(id)
            )
        ''')

        # team_members
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS team_members (
                team_id         INTEGER NOT NULL,
                user_id         INTEGER,
                full_name       TEXT,
                group_name      TEXT,
                PRIMARY KEY (team_id, user_id),
                FOREIGN KEY (team_id) REFERENCES teams(id)
            )
        ''')

        # entities (факультеты, центры, руководство)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS entities (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_type     TEXT NOT NULL,
                slug            TEXT NOT NULL UNIQUE,
                title           TEXT NOT NULL,
                short_title     TEXT,
                description     TEXT,
                chair           TEXT,
                deputy          TEXT,
                deputy1         TEXT,
                chair_photo     TEXT,
                deputy_photo    TEXT,
                deputy1_photo   TEXT,
                sort_order      INTEGER DEFAULT 999,
                active          INTEGER DEFAULT 1,
                created_at      TEXT DEFAULT (datetime('now')),
                updated_at      TEXT DEFAULT (datetime('now'))
            )
        ''')

        # buildings
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS buildings (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                number      TEXT NOT NULL,
                address     TEXT NOT NULL,
                sort_order  INTEGER DEFAULT 999
            )
        ''')

        conn.commit()

    logger.info("Все необходимые таблицы проверены/созданы")


# ────────────────────────────────────────────────
#   Функции чтения данных
# ────────────────────────────────────────────────

def get_entity(entity_type: str, slug: str) -> dict | None:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT title, description, chair, deputy, deputy1,
                   chair_photo, deputy_photo, deputy1_photo
            FROM entities
            WHERE entity_type = ? AND slug = ? AND active = 1
        ''', (entity_type, slug))
        row = cursor.fetchone()
        if not row:
            return None
        return {
            'title': row[0],
            'description': row[1],
            'chair': row[2],
            'deputy': row[3],
            'deputy1': row[4],
            'chair_photo': row[5],
            'deputy_photo': row[6],
            'deputy1_photo': row[7],
        }


def get_all_faculties() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT slug, title, sort_order
            FROM entities
            WHERE entity_type = 'faculty' AND active = 1
            ORDER BY sort_order ASC, title ASC
        ''')
        rows = cursor.fetchall()
        return [{'slug': r['slug'], 'title': r['title']} for r in rows]


def get_all_centers() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT slug, title, sort_order
            FROM entities
            WHERE entity_type = 'center' AND active = 1
            ORDER BY sort_order ASC, title ASC
        ''')
        rows = cursor.fetchall()
        return [{'slug': r['slug'], 'title': r['title']} for r in rows]


# database.py

def get_buildings():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT number, address, sort_order
            FROM buildings
            ORDER BY sort_order ASC, number ASC
        ''')
        rows = cursor.fetchall()

        if not rows:
            return "Список корпусов пока пуст."

        lines = []
        for row in rows:
            lines.append(f"**Корпус {row['number']}** — {row['address']}")

        return "\n\n".join(lines)   


def get_upcoming_events():
    today = datetime.now().date()
    next_month = today + timedelta(days=30)

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT 
                id, title, description, date, time, place, 
                poster_file_id, quota, event_type, faculty, 
                creator_id, created_at
            FROM events
            WHERE date BETWEEN ? AND ?
            ORDER BY date ASC
        ''', (today.strftime('%Y-%m-%d'), next_month.strftime('%Y-%m-%d')))
        rows = cursor.fetchall()

    return [dict(row) for row in rows]


def get_event_by_id(event_id: int) -> dict | None:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT 
                id, title, description, date, time, place, 
                poster_file_id, quota, event_type, faculty, 
                creator_id, created_at
            FROM events 
            WHERE id = ?
        ''', (event_id,))
        row = cursor.fetchone()
        if row:
            return dict(row)
    return None


def is_registered(user_id: int, event_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM registrations WHERE user_id = ? AND event_id = ?",
            (user_id, event_id)
        )
        return cursor.fetchone() is not None


def register_user(user_id: int, event_id: int):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT INTO registrations (user_id, event_id) VALUES (?, ?)',
                (user_id, event_id)
            )
            conn.commit()
        except sqlite3.IntegrityError:
            pass


def unregister_user(user_id: int, event_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT 1 FROM registrations WHERE user_id = ? AND event_id = ?',
            (user_id, event_id)
        )
        existed = cursor.fetchone() is not None

        cursor.execute(
            'DELETE FROM registrations WHERE user_id = ? AND event_id = ?',
            (user_id, event_id)
        )
        conn.commit()
        return existed


def create_event(data: dict, creator_id: int):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO events 
            (title, description, date, time, place, poster_file_id, quota, 
             event_type, faculty, creator_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['title'],
            data.get('description'),
            data['date'],
            data.get('time'),
            data.get('place'),
            data.get('poster_file_id'),
            data.get('quota', 0),
            data.get('event_type', 'global'),
            data.get('faculty'),
            creator_id
        ))
        conn.commit()


def delete_event(event_id: int):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM events WHERE id = ?', (event_id,))
        cursor.execute('DELETE FROM registrations WHERE event_id = ?', (event_id,))
        cursor.execute('DELETE FROM teams WHERE event_id = ?', (event_id,))
        cursor.execute('DELETE FROM team_members WHERE team_id IN (SELECT id FROM teams WHERE event_id = ?)', (event_id,))
        conn.commit()

def get_user_info(user_id: int) -> dict | None:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT full_name, course, faculty, group_name FROM users WHERE user_id = ?',
            (user_id,)
        )
        row = cursor.fetchone()
        if row:
            return dict(row)
    return None


def save_user_data(user_id: int, data: dict):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO users 
            (user_id, full_name, course, faculty, group_name)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            user_id,
            data['full_name'],
            data.get('course'),
            data.get('faculty'),
            data.get('group_name')
        ))
        conn.commit()


def get_faculty_activists(faculty: str) -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT user_id, full_name, course, group_name
            FROM users
            WHERE faculty = ?
            ORDER BY course ASC, full_name ASC
        ''', (faculty,))
        rows = cursor.fetchall()
        return [dict(r) for r in rows]

def get_current_count(event_id: int, event_type: str) -> int:
    """Возвращает текущее количество занятых мест/команд"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        if event_type == 'global':
            cursor.execute("SELECT COUNT(*) FROM registrations WHERE event_id = ?", (event_id,))
        else:  # faculty — считаем команды
            cursor.execute("SELECT COUNT(*) FROM teams WHERE event_id = ?", (event_id,))
        
        count = cursor.fetchone()[0]
        return count
    
def is_participant_in_event(user_id: int, event_id: int) -> bool:
    """True, если пользователь — капитан или член любой команды на мероприятии"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 1 FROM teams 
            WHERE event_id = ? AND captain_id = ?
            UNION
            SELECT 1 FROM team_members tm
            JOIN teams t ON tm.team_id = t.id
            WHERE t.event_id = ? AND tm.user_id = ?
        """, (event_id, user_id, event_id, user_id))
        return cursor.fetchone() is not None
    
def can_create_event(user_id: int, faculty: str | None = None) -> bool:
    print(f"[DEBUG can_create_event] user_id = {user_id}, faculty = {faculty}")
    print(f"  → CHAIRMAN_IDS содержит? {user_id in CHAIRMAN_IDS}")
    print(f"  → Есть в каком-либо FACULTY_ADMINS? {any(user_id in admins for admins in FACULTY_ADMINS.values())}")
    
    if user_id in CHAIRMAN_IDS:
        print("  → Права есть: председатель")
        return True
    
    for fac, admins in FACULTY_ADMINS.items():
        if user_id in admins:
            print(f"  → Права есть: админ факультета {fac}")
            return True
    
    print("  → Прав НЕТ")
    return False