import os
import asyncio
import logging
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ConversationHandler, filters, ContextTypes
import pytz
from database import Database
from scheduler import ReminderScheduler


logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

CHOOSING_LANGUAGE, CHOOSING_ACTION, ENTERING_DATE, ENTERING_TIME, ENTERING_DESCRIPTION = range(5)

TRANSLATIONS = {
    'ru': {
        'welcome': "Привет, {}!\n\nЯ помогу тебе не забыть о важных визитах.\nЯ буду напоминать тебе каждые 20 минут за 2 часа до визита.\n\nВыбери действие:",
        'choose_action': 'Выбери действие:',
        'add_appointment': '📅 Добавить визит',
        'my_appointments': '📋 Мои визиты',
        'cancel_appointment': '❌ Отменить визит',
        'enter_date': 'Введите дату визита в формате ДД.ММ.ГГГГ\nНапример: 26.07.2026',
        'enter_time': 'Теперь введите время в формате ЧЧ:ММ\nНапример: 14:30',
        'enter_description': 'Введите описание визита (например: \'Встреча с врачом\'):\nИли отправьте \'-\' чтобы пропустить',
        'date_accepted': 'Дата принята: {}\n\n',
        'time_accepted': 'Время принято: {}\n\n',
        'invalid_date': 'Неверный формат даты. Попробуйте еще раз.\nФормат: ДД.ММ.ГГГГ (например, 26.07.2026)',
        'invalid_time': 'Неверный формат времени. Попробуйте еще раз.\nФормат: ЧЧ:ММ (например, 14:30)',
        'past_datetime': '❌ Дата и время визита должны быть в будущем!\n\nПопробуйте добавить визит снова.',
        'appointment_added': '✅ Визит успешно добавлен!\n\n📅 Дата: {}\n🕐 Время: {}\n📝 Описание: {}\n\nЯ начну напоминать вам за 2 часа до визита каждые 20 минут.',
        'no_appointments': 'У вас нет запланированных визитов.\nИспользуйте \'📅 Добавить визит\' чтобы создать новый.',
        'appointments_list': '📋 Ваши визиты:\n\n',
        'no_appointments_cancel': 'У вас нет запланированных визитов для отмены.',
        'choose_appointment_cancel': 'Выберите визит для отмены:',
        'cancel_button': '❌ Отмена',
        'cancel_aborted': 'Отмена отменена.',
        'appointment_canceled': '✅ Визит #{} успешно отменен!',
        'action_canceled': 'Действие отменено.',
        'use_buttons': 'Пожалуйста, используйте кнопки меню.',
        'default_description': 'Визит',
        'choose_language': 'Выберите язык / Choose language:'
    },
    'en': {
        'welcome': "Hello, {}!\n\nI will help you remember important appointments.\nI will remind you every 20 minutes starting 2 hours before the appointment.\n\nChoose an action:",
        'choose_action': 'Choose an action:',
        'add_appointment': '📅 Add appointment',
        'my_appointments': '📋 My appointments',
        'cancel_appointment': '❌ Cancel appointment',
        'enter_date': 'Enter appointment date in format DD.MM.YYYY\nFor example: 26.07.2026',
        'enter_time': 'Now enter time in format HH:MM\nFor example: 14:30',
        'enter_description': 'Enter appointment description (for example: \'Doctor appointment\'):\nOr send \'-\' to skip',
        'date_accepted': 'Date accepted: {}\n\n',
        'time_accepted': 'Time accepted: {}\n\n',
        'invalid_date': 'Invalid date format. Please try again.\nFormat: DD.MM.YYYY (for example, 26.07.2026)',
        'invalid_time': 'Invalid time format. Please try again.\nFormat: HH:MM (for example, 14:30)',
        'past_datetime': '❌ Appointment date and time must be in the future!\n\nPlease try adding the appointment again.',
        'appointment_added': '✅ Appointment successfully added!\n\n📅 Date: {}\n🕐 Time: {}\n📝 Description: {}\n\nI will start reminding you 2 hours before the appointment every 20 minutes.',
        'no_appointments': 'You have no scheduled appointments.\nUse \'📅 Add appointment\' to create a new one.',
        'appointments_list': '📋 Your appointments:\n\n',
        'no_appointments_cancel': 'You have no scheduled appointments to cancel.',
        'choose_appointment_cancel': 'Choose appointment to cancel:',
        'cancel_button': '❌ Cancel',
        'cancel_aborted': 'Cancellation cancelled.',
        'appointment_canceled': '✅ Appointment #{} successfully cancelled!',
        'action_canceled': 'Action cancelled.',
        'use_buttons': 'Please use the menu buttons.',
        'default_description': 'Appointment',
        'choose_language': 'Выберите язык / Choose language:'
    }
}

db = Database()
scheduler = None


def get_text(lang: str, key: str) -> str:
    return TRANSLATIONS.get(lang, TRANSLATIONS['en']).get(key, key)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if 'language' not in context.user_data:
        keyboard = [['🇷🇺 Русский', '🇬🇧 English']]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)
        await update.message.reply_text(
            get_text('ru', 'choose_language'),
            reply_markup=reply_markup
        )
        return CHOOSING_LANGUAGE

    lang = context.user_data['language']
    keyboard = [
        [get_text(lang, 'add_appointment')],
        [get_text(lang, 'my_appointments')],
        [get_text(lang, 'cancel_appointment')]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(
        get_text(lang, 'welcome').format(user.first_name),
        reply_markup=reply_markup
    )
    return CHOOSING_ACTION


async def choose_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if '🇷🇺' in text or 'Русский' in text:
        context.user_data['language'] = 'ru'
    elif '🇬🇧' in text or 'English' in text:
        context.user_data['language'] = 'en'
    else:
        await update.message.reply_text(get_text('ru', 'choose_language'))
        return CHOOSING_LANGUAGE

    lang = context.user_data['language']
    user = update.effective_user
    keyboard = [
        [get_text(lang, 'add_appointment')],
        [get_text(lang, 'my_appointments')],
        [get_text(lang, 'cancel_appointment')]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(
        get_text(lang, 'welcome').format(user.first_name),
        reply_markup=reply_markup
    )
    return CHOOSING_ACTION


async def choosing_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    lang = context.user_data.get('language', 'en')

    add_text = get_text(lang, 'add_appointment')
    my_text = get_text(lang, 'my_appointments')
    cancel_text = get_text(lang, 'cancel_appointment')

    if text == add_text:
        await update.message.reply_text(
            get_text(lang, 'enter_date'),
            reply_markup=ReplyKeyboardRemove()
        )
        return ENTERING_DATE
    elif text == my_text:
        await show_appointments(update, context)
        return CHOOSING_ACTION
    elif text == cancel_text:
        await cancel_appointment_start(update, context)
        return CHOOSING_ACTION
    else:
        await update.message.reply_text(get_text(lang, 'use_buttons'))
        return CHOOSING_ACTION


async def entering_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    date_text = update.message.text.strip()
    lang = context.user_data.get('language', 'en')

    try:
        date_obj = datetime.strptime(date_text, "%d.%m.%Y")
        context.user_data['appointment_date'] = date_obj.date()
        await update.message.reply_text(
            get_text(lang, 'date_accepted').format(date_obj.strftime('%d.%m.%Y')) +
            get_text(lang, 'enter_time')
        )
        return ENTERING_TIME
    except ValueError:
        await update.message.reply_text(get_text(lang, 'invalid_date'))
        return ENTERING_DATE


async def entering_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    time_text = update.message.text.strip()
    lang = context.user_data.get('language', 'en')

    try:
        time_obj = datetime.strptime(time_text, "%H:%M").time()
        context.user_data['appointment_time'] = time_obj
        await update.message.reply_text(
            get_text(lang, 'time_accepted').format(time_obj.strftime('%H:%M')) +
            get_text(lang, 'enter_description')
        )
        return ENTERING_DESCRIPTION
    except ValueError:
        await update.message.reply_text(get_text(lang, 'invalid_time'))
        return ENTERING_TIME


async def entering_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    description = update.message.text.strip()
    lang = context.user_data.get('language', 'en')

    if description == '-':
        description = get_text(lang, 'default_description')

    date = context.user_data['appointment_date']
    time = context.user_data['appointment_time']
    appointment_datetime = datetime.combine(date, time)
    appointment_datetime = pytz.UTC.localize(appointment_datetime)

    if appointment_datetime <= datetime.now(pytz.UTC):
        await update.message.reply_text(
            get_text(lang, 'past_datetime'),
            reply_markup=get_main_keyboard(lang)
        )
        return CHOOSING_ACTION

    user_id = update.effective_user.id
    db.add_appointment(user_id, appointment_datetime, description)

    await update.message.reply_text(
        get_text(lang, 'appointment_added').format(
            appointment_datetime.strftime('%d.%m.%Y'),
            appointment_datetime.strftime('%H:%M'),
            description
        ),
        reply_markup=get_main_keyboard(lang)
    )

    # keep language, drop the rest
    saved_lang = context.user_data.get('language')
    context.user_data.clear()
    context.user_data['language'] = saved_lang

    return CHOOSING_ACTION


async def show_appointments(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = context.user_data.get('language', 'en')
    appointments = db.get_user_appointments(user_id)

    if not appointments:
        await update.message.reply_text(get_text(lang, 'no_appointments'))
        return

    message = get_text(lang, 'appointments_list')
    for apt in appointments:
        apt_datetime = datetime.fromisoformat(apt['appointment_datetime'])
        description = apt['description'] or get_text(lang, 'default_description')
        message += f"🔹 ID: {apt['id']}\n"
        message += f"📅 {apt_datetime.strftime('%d.%m.%Y %H:%M')}\n"
        message += f"📝 {description}\n\n"

    await update.message.reply_text(message)


async def cancel_appointment_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = context.user_data.get('language', 'en')
    appointments = db.get_user_appointments(user_id)

    if not appointments:
        await update.message.reply_text(get_text(lang, 'no_appointments_cancel'))
        return

    keyboard = []
    for apt in appointments:
        apt_datetime = datetime.fromisoformat(apt['appointment_datetime'])
        description = apt['description'] or get_text(lang, 'default_description')
        btn_text = f"{apt_datetime.strftime('%d.%m %H:%M')} - {description}"
        keyboard.append([InlineKeyboardButton(btn_text, callback_data=f"cancel_{apt['id']}")])

    keyboard.append([InlineKeyboardButton(get_text(lang, 'cancel_button'), callback_data="cancel_abort")])
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        get_text(lang, 'choose_appointment_cancel'),
        reply_markup=reply_markup
    )


async def cancel_appointment_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang = context.user_data.get('language', 'en')

    if query.data == "cancel_abort":
        await query.edit_message_text(get_text(lang, 'cancel_aborted'))
        return

    appointment_id = int(query.data.split("_")[1])
    db.delete_appointment(appointment_id)
    await query.edit_message_text(
        get_text(lang, 'appointment_canceled').format(appointment_id)
    )


async def cancel_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('language', 'en')
    await update.message.reply_text(
        get_text(lang, 'action_canceled'),
        reply_markup=get_main_keyboard(lang)
    )
    saved_lang = context.user_data.get('language')
    context.user_data.clear()
    context.user_data['language'] = saved_lang
    return CHOOSING_ACTION


def get_main_keyboard(lang: str):
    keyboard = [
        [get_text(lang, 'add_appointment')],
        [get_text(lang, 'my_appointments')],
        [get_text(lang, 'cancel_appointment')]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


async def send_notification(user_id: int, message: str):
    try:
        await application.bot.send_message(chat_id=user_id, text=message)
        logger.info(f"Notification sent to user {user_id}")
    except Exception as e:
        logger.error(f"Failed to send notification to user {user_id}: {e}")


async def post_init(application: Application):
    global scheduler
    scheduler = ReminderScheduler(db, send_notification)
    asyncio.create_task(scheduler.start_monitoring())
    logger.info("Scheduler started")


def main():
    global application

    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN not found in environment variables!")
        return

    application = Application.builder().token(token).post_init(post_init).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            CHOOSING_LANGUAGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, choose_language)
            ],
            CHOOSING_ACTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, choosing_action)
            ],
            ENTERING_DATE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, entering_date)
            ],
            ENTERING_TIME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, entering_time)
            ],
            ENTERING_DESCRIPTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, entering_description)
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel_conversation)],
    )

    application.add_handler(conv_handler)
    application.add_handler(CallbackQueryHandler(cancel_appointment_callback, pattern="^cancel_"))

    logger.info("Bot started")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
