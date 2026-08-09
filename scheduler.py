import asyncio
from datetime import datetime, timedelta
from typing import Callable
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger
import pytz
from database import Database


class ReminderScheduler:
    def __init__(self, db: Database, send_notification_callback: Callable):
        self.db = db
        self.send_notification = send_notification_callback
        self.scheduler = AsyncIOScheduler(timezone=pytz.UTC)
        self.scheduler.start()

    async def check_and_schedule_reminders(self):
        appointments = self.db.get_all_active_appointments()
        now = datetime.now(pytz.UTC)

        for appointment in appointments:
            apt_id = appointment['id']
            user_id = appointment['user_id']
            description = appointment['description'] or "Визит"
            last_reminder = appointment['last_reminder_sent']

            apt_dt = datetime.fromisoformat(appointment['appointment_datetime'])
            if apt_dt.tzinfo is None:
                apt_dt = pytz.UTC.localize(apt_dt)

            # window starts 2 hours before the appointment
            reminder_start = apt_dt - timedelta(hours=2)

            if apt_dt < now:
                self.db.mark_completed(apt_id)
                continue

            if now < reminder_start:
                self.schedule_reminder(apt_id, user_id, description, reminder_start, apt_dt)
                continue

            # we're inside the reminder window
            if last_reminder:
                last_dt = datetime.fromisoformat(last_reminder)
                if last_dt.tzinfo is None:
                    last_dt = pytz.UTC.localize(last_dt)

                if now - last_dt < timedelta(minutes=20):
                    next_time = last_dt + timedelta(minutes=20)
                    if next_time < apt_dt:
                        self.schedule_reminder(apt_id, user_id, description, next_time, apt_dt)
                    continue

            await self.send_reminder(apt_id, user_id, description, apt_dt)

    async def send_reminder(self, appointment_id: int, user_id: int, description: str, apt_dt: datetime):
        time_until = apt_dt - datetime.now(pytz.UTC)
        hours = int(time_until.total_seconds() // 3600)
        minutes = int((time_until.total_seconds() % 3600) // 60)

        time_str = f"{hours} ч {minutes} мин" if hours > 0 else f"{minutes} мин"
        message = f"⏰ Напоминание!\n\n📅 {description}\n🕐 Осталось: {time_str}\n📍 Время визита: {apt_dt.strftime('%d.%m.%Y %H:%M')}"

        await self.send_notification(user_id, message)
        self.db.update_last_reminder(appointment_id, datetime.now(pytz.UTC))

        next_time = datetime.now(pytz.UTC) + timedelta(minutes=20)
        if next_time < apt_dt:
            self.schedule_reminder(appointment_id, user_id, description, next_time, apt_dt)

    def schedule_reminder(self, appointment_id: int, user_id: int, description: str,
                          reminder_time: datetime, apt_dt: datetime):
        job_id = f"reminder_{appointment_id}_{reminder_time.timestamp()}"
        if self.scheduler.get_job(job_id):
            return
        self.scheduler.add_job(
            self.send_reminder,
            trigger=DateTrigger(run_date=reminder_time),
            args=[appointment_id, user_id, description, apt_dt],
            id=job_id,
            replace_existing=True
        )

    async def start_monitoring(self):
        while True:
            await self.check_and_schedule_reminders()
            await asyncio.sleep(300)

    def stop(self):
        self.scheduler.shutdown()
