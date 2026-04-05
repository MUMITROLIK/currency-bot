# 💱 Currency Bot — Telegram бот-конвертер валют

## Описание

Telegram-бот для конвертации валют с актуальными курсами.
Поддерживает 160+ валют. Курсы обновляются раз в час и кэшируются.

## Технологии

- **Python 3.11+**
- `python-telegram-bot 20.x`
- `httpx` — async HTTP-клиент
- `python-dotenv`
- **ExchangeRate-API** — бесплатный план (1500 запросов/месяц)

## Установка

```bash
cd currency_bot
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Настройка

1. Получите бесплатный API-ключ на [exchangerate-api.com](https://www.exchangerate-api.com/)
2. Создайте `.env`:

```env
TELEGRAM_TOKEN=123456789:ABCdef...
EXCHANGE_API_KEY=abcdef1234567890
```

## Запуск

```bash
python bot.py
```

## Примеры использования

```
/convert 100 USD UAH
💱 Конвертация валют

🇺🇸 100.00 USD
⬇️
🇺🇦 3 720.00 UAH

📊 Курс: 1 USD = 37.2000 UAH

/convert 1000 UAH EUR
💱 Конвертация валют

🇺🇦 1 000.00 UAH
⬇️
🇪🇺 24.3800 EUR

/rates
💵 Курсы валют к 1 USD

🇪🇺 EUR: 0.9280
🇺🇦 UAH: 37.2000
🇬🇧 GBP: 0.7910
🇯🇵 JPY: 149.8500
...
```

> **Скриншот:** `[screenshot placeholder]`
