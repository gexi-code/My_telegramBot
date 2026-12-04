import hmac
import os

from flask import Flask, abort, request
import telebot
from telebot.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


API_TOKEN = required_env("API_TOKEN")
RECEIVER_ID = int(required_env("RECEIVER_ID"))
WEBHOOK_SECRET = required_env("WEBHOOK_SECRET")
WEBHOOK_PATH = required_env("WEBHOOK_PATH").strip("/")
PUBLIC_URL = (os.getenv("RENDER_EXTERNAL_URL") or os.getenv("PUBLIC_URL") or "").rstrip("/")
if not PUBLIC_URL:
    raise RuntimeError("Missing Render public URL (RENDER_EXTERNAL_URL)")

if not WEBHOOK_PATH:
    raise RuntimeError("WEBHOOK_PATH must not be empty")
if not PUBLIC_URL.startswith("https://"):
    raise RuntimeError("RENDER_EXTERNAL_URL must be an HTTPS URL")

bot = telebot.TeleBot(API_TOKEN)
app = Flask(__name__)

# Consent is kept in memory. If Render restarts the service, users must consent again.
consented_users = set()


def consent_keyboard():
    keyboard = InlineKeyboardMarkup()
    keyboard.row(
        InlineKeyboardButton("موافقم و ادامه می‌دهم", callback_data="consent_yes"),
        InlineKeyboardButton("موافق نیستم", callback_data="consent_no"),
    )
    return keyboard


def consent_notice(chat_id: int):
    bot.send_message(
        chat_id,
        "🔒 قبل از ارسال پیام، لطفاً این نکته را بخوان:\n\n"
        "اگر موافقت کنی، متن و محتوای پیام تو به همراه نام، نام خانوادگی، "
        "نام کاربری (در صورت وجود) و شناسه عددی تلگرامت برای مدیر ربات ارسال می‌شود.\n"
        "پس پیام‌ها ناشناس نیستند. فقط در صورت رضایت خودت موافقت کن.",
        reply_markup=consent_keyboard(),
    )


def sender_info(user) -> str:
    name = " ".join(filter(None, [user.first_name, user.last_name])) or "ثبت نشده"
    username = f"@{user.username}" if user.username else "ندارد"
    return (
        f"👤 نام: {name}\n"
        f"🔗 یوزرنیم: {username}\n"
        f"🆔 آیدی: {user.id}"
    )


@bot.message_handler(commands=["start"])
def first_message(message):
    if message.from_user.id in consented_users:
        bot.send_message(
            message.chat.id,
            "موافقتت ثبت شده است. می‌توانی پیامت را ارسال کنی.",
        )
    else:
        consent_notice(message.chat.id)


@bot.callback_query_handler(func=lambda call: call.data in ["consent_yes", "consent_no"])
def handle_consent(call):
    user_id = call.from_user.id
    bot.answer_callback_query(call.id)

    if call.data == "consent_yes":
        consented_users.add(user_id)
        bot.send_message(
            call.message.chat.id,
            "✅ موافقتت ثبت شد. حالا می‌توانی پیام یا فایل خود را ارسال کنی.",
        )
    else:
        consented_users.discard(user_id)
        bot.send_message(
            call.message.chat.id,
            "موافقت ثبت نشد و هیچ پیامی از تو برای مدیر ارسال نمی‌شود.",
        )


@bot.message_handler(
    content_types=["text", "photo", "video", "voice", "document", "audio", "sticker"]
)
def forward(message):
    if message.from_user.id not in consented_users:
        consent_notice(message.chat.id)
        return

    try:
        bot.send_message(
            RECEIVER_ID,
            f"📩 پیام جدید با رضایت فرستنده\n\n{sender_info(message.from_user)}",
        )
        bot.copy_message(RECEIVER_ID, message.chat.id, message.message_id)
        bot.reply_to(message, "✅ پیامت ارسال شد.")
    except telebot.apihelper.ApiTelegramException:
        bot.reply_to(message, "❌ ارسال نشد؛ لطفاً بعداً دوباره امتحان کن.")


@app.get("/")
def home():
    return "Telegram bot webhook is running", 200


@app.get("/health")
def health():
    return {"status": "ok"}, 200


def telegram_webhook():
    received_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not hmac.compare_digest(received_secret, WEBHOOK_SECRET):
        abort(403)

    payload = request.get_json(silent=True)
    if not payload:
        abort(400)

    update = Update.de_json(payload)
    bot.process_new_updates([update])
    return "ok", 200


app.add_url_rule(
    f"/{WEBHOOK_PATH}",
    endpoint="telegram_webhook",
    view_func=telegram_webhook,
    methods=["POST"],
)

# Register this public HTTPS endpoint with Telegram when the app starts.
webhook_url = f"{PUBLIC_URL}/{WEBHOOK_PATH}"
bot.set_webhook(url=webhook_url, secret_token=WEBHOOK_SECRET)
