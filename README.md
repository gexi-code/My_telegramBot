Telegram Message Relay Bot

Anyone who messages this bot has their message forwarded, together with their details (name, username and ID), to a single fixed recipient. The sender only sees a delivery confirmation and never learns who the recipient is.

Features
Forwards text, photos, videos, voice messages, documents, audio and stickers
Shows the sender's name, username and numeric ID to the recipient
Includes a tiny HTTP server for hosts such as Render that require an open port
Written in Python with pyTelegramBotAPI (telebot)
Project structure
.
├── bot.py              # main bot code
├── requirements.txt    # dependencies
├── .env.example        # example environment variables
├── .gitignore
└── README.md
Requirements
Python 3.9 or newer
A bot token from @BotFather (use /newbot)
The recipient's numeric Telegram ID (for example, from @userinfobot)
The recipient must send /start to the bot once. Otherwise Telegram will not let the bot message them.
Running locally
bash
python -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # on Windows: copy .env.example .env

Open .env and fill in your values:

BOT_TOKEN=your_bot_token
RECEIVER_ID=123456789

Then start the bot:

bash
python bot.py
Environment variables
Name	Description
BOT_TOKEN	Bot token from BotFather
RECEIVER_ID	Numeric ID of the person who receives the messages
PORT	Port for the HTTP server (hosts set this automatically; defaults to 8000)
Deploying on Render
Push the project to GitHub.
In Render, choose New → Web Service and connect the repository.
Build Command: pip install -r requirements.txt
Start Command: python bot.py
Instance Type: Free
Under Environment, add BOT_TOKEN and RECEIVER_ID.
After the deploy finishes, ping the service URL (https://your-service.onrender.com) every 5 minutes with a monitoring service such as UptimeRobot or cron-job.org. Free Render web services spin down after 15 minutes without inbound traffic.
Security notes
Never hard-code the token, and never commit your .env file.
If the token leaks, send /revoke to BotFather and replace it with the new one.
Do not run the bot in two places with the same token, or you will get a 409 Conflict error.
Limitations
The bot is public: anyone who knows its username can message it.
Render may restart a free service at any time, and its filesystem is ephemeral.
