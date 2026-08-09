import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
    DATABASE_PATH = os.getenv('DATABASE_PATH', 'appointments.db')
    TIMEZONE = os.getenv('TIMEZONE', 'UTC')
    REMINDER_INTERVAL_MINUTES = int(os.getenv('REMINDER_INTERVAL_MINUTES', '20'))
    REMINDER_START_HOURS_BEFORE = int(os.getenv('REMINDER_START_HOURS_BEFORE', '2'))
    CHECK_INTERVAL_SECONDS = int(os.getenv('CHECK_INTERVAL_SECONDS', '300'))

    @classmethod
    def validate(cls):
        if not cls.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN не установлен!")
        if cls.REMINDER_INTERVAL_MINUTES <= 0:
            raise ValueError("REMINDER_INTERVAL_MINUTES должен быть больше 0")
        if cls.REMINDER_START_HOURS_BEFORE <= 0:
            raise ValueError("REMINDER_START_HOURS_BEFORE должен быть больше 0")
