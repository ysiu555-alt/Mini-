import sqlite3
from datetime import datetime
from typing import List, Optional, Tuple


class Database:
    def __init__(self, db_path: str = "appointments.db"):
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                appointment_datetime TEXT NOT NULL,
                description TEXT,
                created_at TEXT NOT NULL,
                is_completed INTEGER DEFAULT 0,
                last_reminder_sent TEXT
            )
        ''')
        conn.commit()
        conn.close()

    def add_appointment(self, user_id: int, appointment_datetime: datetime, description: str = "") -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO appointments (user_id, appointment_datetime, description, created_at)
            VALUES (?, ?, ?, ?)
        ''', (user_id, appointment_datetime.isoformat(), description, datetime.now().isoformat()))
        appointment_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return appointment_id

    def get_user_appointments(self, user_id: int, include_completed: bool = False) -> List[Tuple]:
        conn = self.get_connection()
        cursor = conn.cursor()
        if include_completed:
            cursor.execute('''
                SELECT id, appointment_datetime, description, is_completed, last_reminder_sent
                FROM appointments
                WHERE user_id = ?
                ORDER BY appointment_datetime ASC
            ''', (user_id,))
        else:
            cursor.execute('''
                SELECT id, appointment_datetime, description, is_completed, last_reminder_sent
                FROM appointments
                WHERE user_id = ? AND is_completed = 0
                ORDER BY appointment_datetime ASC
            ''', (user_id,))
        results = cursor.fetchall()
        conn.close()
        return results

    def get_appointment(self, appointment_id: int) -> Optional[Tuple]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, user_id, appointment_datetime, description, is_completed, last_reminder_sent
            FROM appointments
            WHERE id = ?
        ''', (appointment_id,))
        result = cursor.fetchone()
        conn.close()
        return result

    def get_all_active_appointments(self) -> List[Tuple]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, user_id, appointment_datetime, description, last_reminder_sent
            FROM appointments
            WHERE is_completed = 0
            ORDER BY appointment_datetime ASC
        ''')
        results = cursor.fetchall()
        conn.close()
        return results

    def update_last_reminder(self, appointment_id: int, reminder_time: datetime):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE appointments
            SET last_reminder_sent = ?
            WHERE id = ?
        ''', (reminder_time.isoformat(), appointment_id))
        conn.commit()
        conn.close()

    def mark_completed(self, appointment_id: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE appointments
            SET is_completed = 1
            WHERE id = ?
        ''', (appointment_id,))
        conn.commit()
        conn.close()

    def delete_appointment(self, appointment_id: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM appointments WHERE id = ?', (appointment_id,))
        conn.commit()
        conn.close()
