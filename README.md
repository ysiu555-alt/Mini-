# Mini+ — Appointment Reminder Bot

A Telegram bot that reminds you about upcoming appointments. Once an appointment is within 2 hours, it sends a reminder every 20 minutes until the time arrives.

## Features

- Add appointments with a date, time, and optional description
- View all upcoming appointments
- Cancel any scheduled appointment
- Automatic reminders every 20 minutes starting 2 hours before each appointment
- Supports Russian and English

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Copy the example env file and fill in your token:
   ```bash
   copy .env.example .env
   ```

3. Get a bot token from [@BotFather](https://t.me/BotFather) and put it in `.env`:
   ```
   TELEGRAM_BOT_TOKEN=your_token_here
   ```

## Running

```bash
python bot.py
```

## Configuration

All settings are optional except the token.

| Variable | Default | Description |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | — | **Required.** Your bot token from BotFather |
| `DATABASE_PATH` | `appointments.db` | Path to the SQLite database file |
| `TIMEZONE` | `UTC` | Timezone for the scheduler |
| `REMINDER_INTERVAL_MINUTES` | `20` | How often to send reminders (minutes) |
| `REMINDER_START_HOURS_BEFORE` | `2` | How many hours before an appointment to start reminding |
| `CHECK_INTERVAL_SECONDS` | `300` | How often the scheduler checks for upcoming appointments |

## Usage

Send `/start` to the bot, then use the menu buttons:

- **Add appointment** — enter a date (`DD.MM.YYYY`), time (`HH:MM`), and a description (or `-` to skip)
- **My appointments** — list all upcoming appointments
- **Cancel appointment** — pick an appointment to delete

## Project structure

```
Mini+/
├── bot.py           # handlers and conversation flow
├── database.py      # SQLite wrapper
├── scheduler.py     # reminder scheduling logic
├── config.py        # config from environment variables
├── requirements.txt
└── .env.example
```

## Notes

- All datetimes are stored and compared in UTC.
- Past appointments are automatically marked as completed and stop receiving reminders.
