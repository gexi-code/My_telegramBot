import os
import re
import hashlib
import logging

import telebot
from flask import Flask, request

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("relay-bot")

TOKEN = os.getenv("BOT_TOKEN")
RECEIVER_ID = os.getenv("RECEIVER_ID")

if not TOKEN or not RECEIVER_ID:
    raise SystemExit("BOT_TOKEN و RECEIVER_ID باید تنظیم شده باشند.")

RECEIVER_ID = int(RECEIVER_ID)
bot = telebot.TeleBot(TOKEN, threaded=False)

SECRET = hashlib.sha256(TOKEN.encode()).hexdigest()[:32]
BASE_URL = os.getenv("RENDER_EXTERNAL_URL") or os.getenv("BASE_URL")

CONTENT_TYPES = ["text", "photo", "video", "voice", "document", "audio", "sticker"]

message_to_sender = {}

ID_PATTERN = re.compile(r"🆔 آیدی: (\d+)")


START_BUTTON = "🚀 شروع"


def start_keyboard():
    kb = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(telebot.types.KeyboardButton(START_BUTTON))
    return kb


def say(chat_id, text, markup=None):
    """ارسال پیام ساده (بدون ریپلای)؛ اگر شکست خورد فقط لاگ می‌کند و خطا نمی‌دهد."""
    try:
        bot.send_message(chat_id, text, reply_markup=markup)
    except Exception:
        log.exception("could not send message to %s", chat_id)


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
        say(message.chat.id, "سلام! برای جواب دادن به هر پیام، روی همان پیام (یا پیام «پیام جدید») ریپلای بزن و جوابت را بنویس.")
    else:
        say(message.chat.id, "سلام! پیامت را بنویس تا برسد.", start_keyboard())


@bot.message_handler(func=lambda m: m.text == START_BUTTON and m.from_user.id != RECEIVER_ID)
def start_button(message):
    """وقتی کاربر دکمه‌ی «شروع» را می‌زند، همان خوش‌آمدگویی نشان داده می‌شود (فوروارد نمی‌شود)."""
    say(message.chat.id, "سلام! پیامت را بنویس تا برسد.", start_keyboard())


@bot.message_handler(content_types=CONTENT_TYPES, func=lambda m: m.from_user.id == RECEIVER_ID)
def receiver_reply(message):
    """پیام‌های خود گیرنده: اگر ریپلای باشند، برای فرستنده‌ی اصلی ارسال می‌شوند."""
    if not message.reply_to_message:
        say(message.chat.id, "برای جواب دادن، روی پیام کاربر ریپلای بزن.")
        return

    sender_id = find_sender_id(message.reply_to_message)
    if not sender_id:
        say(message.chat.id, "فرستنده پیدا نشد. روی پیامی که شامل «🆔 آیدی» است ریپلای بزن.")
        return

    try:
        bot.send_message(sender_id, "💬 پاسخ:")
        bot.copy_message(sender_id, message.chat.id, message.message_id)
        say(message.chat.id, "✅ پاسخ ارسال شد.")
    except Exception as e:
        log.exception("reply to %s failed", sender_id)
        say(message.chat.id, f"❌ ارسال نشد: {e}")


@bot.message_handler(content_types=CONTENT_TYPES)
def forward(message):
    """پیام بقیه‌ی کاربران: همراه با اطلاعات فرستنده برای گیرنده ارسال می‌شود."""
    try:
        info = bot.send_message(RECEIVER_ID, f"📩 پیام جدید\n\n{sender_info(message.from_user)}")
        copied = bot.copy_message(RECEIVER_ID, message.chat.id, message.message_id)
        message_to_sender[info.message_id] = message.from_user.id
        message_to_sender[copied.message_id] = message.from_user.id
        say(message.chat.id, "✅ پیامت ارسال شد.")
    except Exception:
        log.exception("forwarding from %s failed", message.from_user.id)
        say(message.chat.id, "❌ ارسال نشد، بعداً امتحان کن.")


app = Flask(__name__)


@app.route("/", methods=["GET", "HEAD"])
def index():
    return "ok", 200


@app.route(f"/webhook/{SECRET}", methods=["POST"])
def webhook():
    try:
        update = telebot.types.Update.de_json(request.get_data().decode("utf-8"))
        bot.process_new_updates([update])
    except Exception:
        log.exception("error while processing update")
    return "", 200


try:
    bot.set_my_commands([telebot.types.BotCommand("start", "شروع")])
except Exception:
    log.exception("could not set commands")

if BASE_URL:
    bot.remove_webhook()
    bot.set_webhook(url=f"{BASE_URL}/webhook/{SECRET}", drop_pending_updates=True)


if __name__ == "__main__":
    bot.remove_webhook()
    bot.infinity_polling()
