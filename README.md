# My_telegramBot
Telegram Anonymous Message Bot
A Telegram bot built with Python, pyTelegramBotAPI, and
Flask. Users can send messages or supported media to the bot after
explicitly consenting to share their message and Telegram profile
details with the configured recipient.
Privacy note: This bot is not anonymous. After a user agrees, the
bot forwards their message together with their first/last name (when
available), username (when available), and numeric Telegram user ID.

Features
- /start displays a privacy notice and consent buttons.
- Users must choose I agree before their messages are forwarded.
- Supports text, photos, videos, voice messages, documents, audio, and
  stickers.
- Forwards the sender's available profile details to the configured
  recipient.
- Uses Telegram Webhook updates through a Flask web server.
- Checks Telegram's webhook secret header.
- Provides /health and / endpoints for service checks.
- Designed for deployment as a Render Web Service.
Tech stack
- Python
- pyTelegramBotAPI
- Flask
- Gunicorn
