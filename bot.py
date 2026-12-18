import os
import io
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import telebot
from PIL import Image
from google import genai

# قراءة المفاتيح من المتغيرات البيئية
BOT_TOKEN = os.environ.get("BOT_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

if not BOT_TOKEN or not GEMINI_API_KEY:
    raise ValueError("تأكد من إضافة BOT_TOKEN و GEMINI_API_KEY في المتغيرات البيئية!")

bot = telebot.TeleBot(BOT_TOKEN)
client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = (
    "أنت مساعد دراسي ذكي لحل الأسئلة والامتحانات. "
    "أجب بدقة ووضوح باللغة العربية (أو بلغة السؤال). "
    "اذكر الإجابة النهائية بوضوح أولاً، ثم خطوات الحل باختصار."
)

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    welcome_text = (
        "أهلاً بك في بوت حل الأسئلة والامتحانات! 🎓\n\n"
        "• ابعت السؤال **نص مكتوب**.\n"
        "• أو ابعت **صورة واضحة** للسؤال أو ورقة الامتحان.\n\n"
        "وهبعتلك الحل والشرح فورًا."
    )
    bot.reply_to(message, welcome_text, parse_mode="Markdown")

@bot.message_handler(content_types=['text'])
def handle_text(message):
    wait_msg = bot.reply_to(message, "⏳ جاري حل السؤال...")
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"{SYSTEM_PROMPT}\n\nالسؤال:\n{message.text}"
        )
        bot.edit_message_text(
            response.text,
            chat_id=message.chat.id,
            message_id=wait_msg.message_id
        )
    except Exception as e:
        bot.edit_message_text(
            f"❌ حصل خطأ أثناء الحل:\n{e}",
            chat_id=message.chat.id,
            message_id=wait_msg.message_id
        )

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    wait_msg = bot.reply_to(message, "⏳ جاري قراءة الصورة وحل الأسئلة...")
    try:
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        image = Image.open(io.BytesIO(downloaded_file))

        caption = message.caption if message.caption else "حل الأسئلة الموجودة في هذه الصورة."
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[f"{SYSTEM_PROMPT}\n\n{caption}", image]
        )
        bot.edit_message_text(
            response.text,
            chat_id=message.chat.id,
            message_id=wait_msg.message_id
        )
    except Exception as e:
        bot.edit_message_text(
            f"❌ حصل خطأ أثناء قراءة الصورة:\n{e}",
            chat_id=message.chat.id,
            message_id=wait_msg.message_id
        )

# سيرفر بسيط عشان Render يفضل شايف البوت شغال على الخطة المجانية
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ABONADY-BOT is running!")

def run_web_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()

if __name__ == "__main__":
    threading.Thread(target=run_web_server, daemon=True).start()
    print("البوت يعمل الآن...")
    bot.infinity_polling()
