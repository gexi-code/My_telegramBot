import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import telebot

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
bot = telebot.TeleBot(TOKEN)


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


# سرور HTTP کوچک: Render انتظار دارد سرویس روی یک پورت جواب بدهد
class Health(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


def run_web():
    port = int(os.getenv("PORT", 8000))
    HTTPServer(("0.0.0.0", port), Health).serve_forever()


threading.Thread(target=run_web, daemon=True).start()
bot.remove_webhook()
bot.infinity_polling()
