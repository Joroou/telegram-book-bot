"""
Telegram бот для поиска книг через Open Library API
"""

import os
import logging
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes
)

from book_api import OpenLibraryAPI

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация API
book_api = OpenLibraryAPI()

# Константы
MAX_BOOKS = 10
MAX_QUERY_LENGTH = 100


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обработчик команды /start
    Отправляет приветственное сообщение с инструкцией
    """
    user = update.effective_user
    welcome_message = (
        f"👋 Привет, {user.first_name}!\n\n"
        f"Я бот для поиска книг 📚\n"
        f"Я помогу найти книги по автору или названию через Open Library API.\n\n"
        f"🔍 *Как использовать:*\n"
        f"• Отправь /books автор или название книги\n"
        f"• Например: /books Достоевский\n"
        f"• Или: /books Война и мир\n\n"
        f"📌 *Доступные команды:*\n"
        f"/start - Показать это сообщение\n"
        f"/help - Получить справку\n"
        f"/books [запрос] - Найти книги\n"
        f"/about - Информация о боте\n\n"
        f"💡 *Совет:* Для точного поиска используйте кавычки, "
        f"например: /books \"Толстой\""
    )
    await update.message.reply_text(welcome_message, parse_mode='Markdown')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обработчик команды /help
    Отправляет справочную информацию
    """
    help_text = (
        "📖 *Справка по использованию бота*\n\n"
        "*Основные команды:*\n"
        "• `/start` - Начать работу с ботом\n"
        "• `/help` - Показать эту справку\n"
        "• `/books [запрос]` - Поиск книг\n"
        "• `/about` - Информация о боте\n\n"
        "*Примеры поиска:*\n"
        "• По автору: `/books Достоевский`\n"
        "• По названию: `/books Преступление и наказание`\n"
        "• Точный поиск: `/books \"Лев Толстой\"`\n\n"
        "*Примечания:*\n"
        "• Поиск происходит по автору и названию одновременно\n"
        "• Показывается до 10 результатов\n"
        "• Вы можете перейти по ссылке для получения подробной информации\n\n"
        "_Бот использует Open Library API для поиска книг_"
    )
    await update.message.reply_text(help_text, parse_mode='Markdown')


async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обработчик команды /about
    Отправляет информацию о боте
    """
    about_text = (
        "ℹ️ *О боте*\n\n"
        "🤖 *Название:* BookSearchBot\n"
        "📚 *Версия:* 1.0.0\n"
        "🔧 *Технологии:*\n"
        "• Python 3.8+\n"
        "• python-telegram-bot\n"
        "• Open Library API\n"
        "• Requests\n\n"
        "📖 *Функционал:*\n"
        "• Поиск книг по автору и названию\n"
        "• Получение информации о книгах\n"
        "• Ссылки на подробные описания\n\n"
        "🔗 *Ссылки:*\n"
        "• [Open Library](https://openlibrary.org)\n"
        "• [Исходный код](#)\n\n"
        "_Бот создан в учебных целях_"
    )
    await update.message.reply_text(about_text, parse_mode='Markdown')


async def search_books(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обработчик команды /books
    Выполняет поиск книг по запросу пользователя
    """
    # Проверяем наличие поискового запроса
    if not context.args:
        error_message = (
            "❌ *Ошибка:* Не указан поисковый запрос!\n\n"
            "📝 *Правильное использование:*\n"
            "`/books автор или название книги`\n\n"
            "📖 *Примеры:*\n"
            "• `/books Достоевский`\n"
            "• `/books Война и мир`"
        )
        await update.message.reply_text(error_message, parse_mode='Markdown')
        return

    # Объединяем аргументы в одну строку
    query = ' '.join(context.args)

    # Проверяем длину запроса
    if len(query) > MAX_QUERY_LENGTH:
        await update.message.reply_text(
            f"❌ *Ошибка:* Поисковый запрос слишком длинный!\n"
            f"Максимальная длина: {MAX_QUERY_LENGTH} символов",
            parse_mode='Markdown'
        )
        return

    # Отправляем сообщение о начале поиска
    searching_msg = await update.message.reply_text(
        f"🔍 *Ищу книги по запросу:* _{query}_\n"
        f"⏳ Пожалуйста, подождите...",
        parse_mode='Markdown'
    )

    try:
        # Выполняем поиск книг
        books = book_api.search_books(query, MAX_BOOKS)

        # Форматируем результат
        result_message = book_api.format_books_message(books, query)

        # Обновляем сообщение с результатами
        await searching_msg.edit_text(result_message, parse_mode='Markdown')

        # Если есть обложки, отправляем первую как пример
        if books and books[0].get('cover_id'):
            cover_url = book_api.get_cover_url(books[0]['cover_id'], 'M')
            if cover_url:
                await update.message.reply_photo(
                    cover_url,
                    caption=f"📖 Пример обложки: {books[0]['title'][:50]}..."
                )

    except Exception as e:
        logger.error(f"Ошибка при поиске книг: {e}")
        error_message = (
            f"❌ *Произошла ошибка при поиске:*\n"
            f"`{str(e)}`\n\n"
            f"💡 *Возможные решения:*\n"
            f"• Проверьте интернет-соединение\n"
            f"• Попробуйте другой поисковый запрос\n"
            f"• Подождите немного и повторите попытку"
        )
        await searching_msg.edit_text(error_message, parse_mode='Markdown')


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обработчик обычных текстовых сообщений
    """
    message_text = update.message.text

    # Если пользователь просто отправил текст без команды
    response = (
        f"ℹ️ Я не понимаю обычные сообщения.\n\n"
        f"Используйте команду `/books` для поиска книг.\n"
        f"Например: `/books {message_text}`\n\n"
        f"Отправьте `/help` для получения справки."
    )
    await update.message.reply_text(response, parse_mode='Markdown')


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Глобальный обработчик ошибок
    """
    logger.error(f"Произошла ошибка: {context.error}")

    error_message = (
        "❌ *Техническая ошибка*\n\n"
        f"```\n{str(context.error)[:200]}...\n```\n\n"
        "Пожалуйста, попробуйте позже или обратитесь к администратору."
    )

    if update and update.effective_message:
        await update.effective_message.reply_text(error_message, parse_mode='Markdown')


def main():
    """
    Главная функция для запуска бота
    """
    # Получаем токен бота из переменных окружения
    token = os.getenv('TELEGRAM_BOT_TOKEN')

    if not token:
        logger.error("Токен бота не найден! Проверьте файл .env")
        return

    # Создаем приложение
    application = Application.builder().token(token).build()

    # Регистрируем обработчики команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("about", about_command))
    application.add_handler(CommandHandler("books", search_books))

    # Регистрируем обработчик текстовых сообщений
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Регистрируем глобальный обработчик ошибок
    application.add_error_handler(error_handler)

    # Запускаем бота
    logger.info("Бот запущен и готов к работе...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()