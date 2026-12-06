import os
import hashlib

import telebot
from flask import Flask, request

# برای اجرای محلی: اگر python-dotenv نصب بود، فایل .env خوانده می‌شود
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

TOKEN = os.getenv("BOT_TOKEN")
RECEIVER_ID = os.getenv("RECEIVER_ID")

if not TOKEN or not RECEIVER_ID:
    raise SystemExit("BOT_TOKEN و RECEIVER_ID باید تنظیم شده باشند.")

RECEIVER_ID = int(RECEIVER_ID)
bot = telebot.TeleBot(TOKEN, threaded=False)

# مسیر مخفی webhook (از روی توکن ساخته می‌شود تا کسی نتواند به آن درخواست جعلی بفرستد)
SECRET = hashlib.sha256(TOKEN.encode()).hexdigest()[:32]
# Render این متغیر را خودکار تنظیم می‌کند
BASE_URL = os.getenv("RENDER_EXTERNAL_URL") or os.getenv("BASE_URL")


def sender_info(u):
    name = " ".join(filter(None, [u.first_name, u.last_name]))
    username = f"@{u.username}" if u.username else "ندارد"
    return f"👤 نام: {name}\n🔗 یوزرنیم: {username}\n🆔 آیدی: {u.id}"


@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(message, "سلام! پیامت را بنویس تا برسد.")


@bot.message_handler(content_types=["text", "photo", "video", "voice", "document", "audio", "sticker"])
def forward(message):
    try:
        bot.send_message(RECEIVER_ID, f"📩 پیام جدید\n\n{sender_info(message.from_user)}")
        bot.copy_message(RECEIVER_ID, message.chat.id, message.message_id)
        bot.reply_to(message, "✅ پیامت ارسال شد.")
    except telebot.apihelper.ApiTelegramException:
        bot.reply_to(message, "❌ ارسال نشد، بعداً امتحان کن.")


app = Flask(__name__)


@app.route("/", methods=["GET", "HEAD"])
def index():
    return "ok", 200


@app.route(f"/webhook/{SECRET}", methods=["POST"])
def webhook():
    update = telebot.types.Update.de_json(request.get_data().decode("utf-8"))
    bot.process_new_updates([update])
    return "", 200


# هنگام بالا آمدن سرویس، آدرس webhook را به تلگرام می‌دهیم
if BASE_URL:
    bot.set_webhook(url=f"{BASE_URL}/webhook/{SECRET}")


# اجرای محلی (بدون webhook): python bot.py
if __name__ == "__main__":
    bot.remove_webhook()
    bot.infinity_polling()
