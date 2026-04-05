"""
Telegram бот-конвертер валют.
Использует бесплатный ExchangeRate-API для получения актуальных курсов.
Курсы кэшируются на 1 час для экономии запросов к API.

Команды:
    /start              — приветственное сообщение
    /convert [сумма] [из] [в] — конвертировать сумму
    /rates              — топ-10 курсов к USD
    /help               — справка по командам
"""

import os
import logging
from datetime import datetime, timedelta

import httpx
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# Загружаем переменные окружения
load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
EXCHANGE_API_KEY = os.getenv("EXCHANGE_API_KEY")  # exchangerate-api.com

# URL для получения курсов валют относительно USD
RATES_URL = f"https://v6.exchangerate-api.com/v6/{EXCHANGE_API_KEY}/latest/USD"

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Кэш для хранения курсов валют
_rates_cache: dict = {}
_cache_time: datetime | None = None
CACHE_TTL = timedelta(hours=1)  # время жизни кэша

# Эмодзи флагов для популярных валют
CURRENCY_FLAGS = {
    "USD": "🇺🇸", "EUR": "🇪🇺", "UAH": "🇺🇦", "GBP": "🇬🇧",
    "JPY": "🇯🇵", "CHF": "🇨🇭", "CAD": "🇨🇦", "AUD": "🇦🇺",
    "CNY": "🇨🇳", "PLN": "🇵🇱", "CZK": "🇨🇿", "HUF": "🇭🇺",
    "SEK": "🇸🇪", "NOK": "🇳🇴", "DKK": "🇩🇰", "TRY": "🇹🇷",
    "RUB": "🇷🇺", "BRL": "🇧🇷", "INR": "🇮🇳", "MXN": "🇲🇽",
    "KZT": "🇰🇿", "BYN": "🇧🇾", "GEL": "🇬🇪", "AMD": "🇦🇲",
}

# Топ-10 валют для отображения в /rates
TOP_CURRENCIES = ["EUR", "UAH", "GBP", "JPY", "CHF", "CAD", "AUD", "CNY", "PLN", "TRY"]


async def get_rates() -> dict | None:
    """
    Получает актуальные курсы валют.
    Использует кэш если он не устарел (TTL = 1 час).
    """
    global _rates_cache, _cache_time

    now = datetime.now()

    # Проверяем кэш
    if _rates_cache and _cache_time and (now - _cache_time) < CACHE_TTL:
        logger.info("Курсы из кэша")
        return _rates_cache

    # Запрашиваем свежие курсы
    logger.info("Запрашиваем курсы с API...")

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(RATES_URL)
            data = resp.json()

        if data.get("result") == "success":
            # Обновляем кэш
            _rates_cache = data["conversion_rates"]
            _cache_time = now
            logger.info(f"Курсы обновлены: {len(_rates_cache)} валют")
            return _rates_cache

        logger.error(f"API вернул ошибку: {data.get('error-type')}")
        return None

    except httpx.RequestError as e:
        logger.error(f"Ошибка сети: {e}")
        return None


def convert_amount(amount: float, from_currency: str, to_currency: str, rates: dict) -> float | None:
    """
    Конвертирует сумму из одной валюты в другую.
    Все курсы в API относительно USD, поэтому конвертируем через USD.
    """
    from_currency = from_currency.upper()
    to_currency = to_currency.upper()

    if from_currency not in rates or to_currency not in rates:
        return None

    # Конвертируем: из исходной валюты в USD, затем в целевую
    amount_in_usd = amount / rates[from_currency]
    result = amount_in_usd * rates[to_currency]
    return result


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик /start."""
    text = (
        "💱 *Бот-конвертер валют*\n\n"
        "📋 *Команды:*\n"
        "/convert \\[сумма\\] \\[из\\] \\[в\\] — конвертировать\n"
        "/rates — топ\\-10 курсов к USD\n"
        "/help — справка\n\n"
        "📌 *Примеры:*\n"
        "`/convert 100 USD UAH`\n"
        "`/convert 50 EUR USD`\n"
        "`/convert 1000 UAH EUR`"
    )
    await update.message.reply_text(text, parse_mode="MarkdownV2")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик /help — показывает справку."""
    text = (
        "💱 *Справка по командам*\n\n"
        "*Конвертация валют:*\n"
        "`/convert 100 USD UAH` — 100 долларов в гривны\n"
        "`/convert 1000 UAH EUR` — 1000 гривен в евро\n"
        "`/convert 50.5 GBP JPY` — 50.5 фунта в йены\n\n"
        "*Популярные коды валют:*\n"
        "🇺🇸 USD — Доллар США\n"
        "🇪🇺 EUR — Евро\n"
        "🇺🇦 UAH — Гривна\n"
        "🇬🇧 GBP — Фунт стерлингов\n"
        "🇯🇵 JPY — Японская йена\n"
        "🇨🇭 CHF — Швейцарский франк\n"
        "🇵🇱 PLN — Польский злотый\n\n"
        "Курсы обновляются каждый час."
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_convert(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Обработчик /convert [сумма] [из] [в].
    Конвертирует сумму из одной валюты в другую.
    """
    if len(context.args) != 3:
        await update.message.reply_text(
            "❌ Неверный формат.\n"
            "Использование: /convert [сумма] [из] [в]\n"
            "Пример: /convert 100 USD UAH"
        )
        return

    # Парсим аргументы
    try:
        amount = float(context.args[0].replace(",", "."))
    except ValueError:
        await update.message.reply_text(
            f"❌ Неверная сумма: `{context.args[0]}`\n"
            "Используйте числа, например: 100, 50.5",
            parse_mode="Markdown",
        )
        return

    from_curr = context.args[1].upper()
    to_curr = context.args[2].upper()

    # Получаем курсы
    rates = await get_rates()

    if rates is None:
        await update.message.reply_text(
            "❌ Не удалось получить курсы валют. Попробуйте позже."
        )
        return

    # Проверяем валидность кодов валют
    if from_curr not in rates:
        await update.message.reply_text(
            f"❌ Неизвестная валюта: *{from_curr}*\n"
            "Используйте стандартные ISO коды (USD, EUR, UAH...)",
            parse_mode="Markdown",
        )
        return

    if to_curr not in rates:
        await update.message.reply_text(
            f"❌ Неизвестная валюта: *{to_curr}*\n"
            "Используйте стандартные ISO коды (USD, EUR, UAH...)",
            parse_mode="Markdown",
        )
        return

    # Выполняем конвертацию
    result = convert_amount(amount, from_curr, to_curr, rates)

    if result is None:
        await update.message.reply_text("❌ Ошибка конвертации. Попробуйте ещё раз.")
        return

    # Получаем эмодзи флагов
    from_flag = CURRENCY_FLAGS.get(from_curr, "🏳️")
    to_flag = CURRENCY_FLAGS.get(to_curr, "🏳️")

    # Вычисляем обратный курс
    rate = result / amount

    # Определяем нужное количество знаков после запятой
    if result >= 100:
        formatted_result = f"{result:,.2f}"
    elif result >= 1:
        formatted_result = f"{result:.4f}"
    else:
        formatted_result = f"{result:.6f}"

    # Обновлено (время кэша)
    cache_age = ""
    if _cache_time:
        minutes_ago = int((datetime.now() - _cache_time).total_seconds() / 60)
        cache_age = f"\n_Курс обновлён {minutes_ago} мин. назад_"

    msg = (
        f"💱 *Конвертация валют*\n\n"
        f"{from_flag} *{amount:,.2f} {from_curr}*\n"
        f"⬇️\n"
        f"{to_flag} *{formatted_result} {to_curr}*\n\n"
        f"📊 Курс: 1 {from_curr} = {rate:.4f} {to_curr}"
        f"{cache_age}"
    )

    await update.message.reply_text(msg, parse_mode="Markdown")


async def cmd_rates(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Обработчик /rates.
    Показывает курсы топ-10 валют относительно 1 USD.
    """
    rates = await get_rates()

    if rates is None:
        await update.message.reply_text(
            "❌ Не удалось получить курсы валют. Попробуйте позже."
        )
        return

    lines = ["💵 *Курсы валют к 1 USD*\n"]

    for currency in TOP_CURRENCIES:
        if currency in rates:
            rate = rates[currency]
            flag = CURRENCY_FLAGS.get(currency, "")
            lines.append(f"{flag} {currency}: `{rate:.4f}`")

    # Время обновления
    if _cache_time:
        update_time = _cache_time.strftime("%H:%M")
        lines.append(f"\n_Обновлено в {update_time}_")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


def main() -> None:
    """Точка входа — запускает бота."""
    if not TELEGRAM_TOKEN:
        raise ValueError("Не задан TELEGRAM_TOKEN в .env файле")
    if not EXCHANGE_API_KEY:
        raise ValueError("Не задан EXCHANGE_API_KEY в .env файле")

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    # Регистрируем обработчики
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("convert", cmd_convert))
    app.add_handler(CommandHandler("rates", cmd_rates))

    print("💱 Бот-конвертер запущен. Для остановки нажмите Ctrl+C")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
