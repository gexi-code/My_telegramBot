import os
import re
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

CONTENT_TYPES = ["text", "photo", "video", "voice", "document", "audio", "sticker"]

# شماره‌ی پیام‌های ارسال‌شده برای گیرنده -> آیدی فرستنده‌ی اصلی
# (در حافظه است و با ری‌استارت سرویس پاک می‌شود؛ پیام اطلاعات فرستنده چون آیدی را در متن دارد، همیشه کار می‌کند)
message_to_sender = {}

ID_PATTERN = re.compile(r"🆔 آیدی: (\d+)")


def sender_info(u):
    name = " ".join(filter(None, [u.first_name, u.last_name]))
    username = f"@{u.username}" if u.username else "ندارد"
    return f"👤 نام: {name}\n🔗 یوزرنیم: {username}\n🆔 آیدی: {u.id}"


def find_sender_id(replied):
    """آیدی فرستنده‌ی اصلی را از پیامی که گیرنده روی آن ریپلای زده پیدا می‌کند."""
    if replied.message_id in message_to_sender:
        return message_to_sender[replied.message_id]
    text = replied.text or replied.caption or ""
    match = ID_PATTERN.search(text)
    return int(match.group(1)) if match else None


@bot.message_handler(commands=["start"])
def start(message):
    if message.from_user.id == RECEIVER_ID:
        bot.reply_to(message, "سلام! برای جواب دادن به هر پیام، روی همان پیام (یا پیام «پیام جدید») ریپلای بزن و جوابت را بنویس.")
    else:
        bot.reply_to(message, "سلام! پیامت را بنویس تا برسد.")


@bot.message_handler(content_types=CONTENT_TYPES, func=lambda m: m.from_user.id == RECEIVER_ID)
def receiver_reply(message):
    """پیام‌های خود گیرنده: اگر ریپلای باشند، برای فرستنده‌ی اصلی ارسال می‌شوند."""
    if not message.reply_to_message:
        bot.reply_to(message, "برای جواب دادن، روی پیام کاربر ریپلای بزن.")
        return

    sender_id = find_sender_id(message.reply_to_message)
    if not sender_id:
        bot.reply_to(message, "فرستنده پیدا نشد. روی پیامی که شامل «🆔 آیدی» است ریپلای بزن.")
        return

    try:
        bot.send_message(sender_id, "💬 پاسخ:")
        bot.copy_message(sender_id, message.chat.id, message.message_id)
        bot.reply_to(message, "✅ پاسخ ارسال شد.")
    except telebot.apihelper.ApiTelegramException:
        bot.reply_to(message, "❌ ارسال نشد؛ احتمالاً کاربر ربات را بلاک کرده.")


@bot.message_handler(content_types=CONTENT_TYPES)
def forward(message):
    """پیام بقیه‌ی کاربران: همراه با اطلاعات فرستنده برای گیرنده ارسال می‌شود."""
    try:
        info = bot.send_message(RECEIVER_ID, f"📩 پیام جدید\n\n{sender_info(message.from_user)}")
        copied = bot.copy_message(RECEIVER_ID, message.chat.id, message.message_id)
        message_to_sender[info.message_id] = message.from_user.id
        message_to_sender[copied.message_id] = message.from_user.id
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
