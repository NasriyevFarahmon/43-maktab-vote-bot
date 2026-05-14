import os
import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# Logging
logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)

# --- KONFIGURATSIYA (FAQAT SHU IDLAR BILAN ISHLAYDI) ---
TOKEN = os.getenv("BOT_TOKEN")
ADMINS = [1050463284, 291618110] # Asosiy adminlar
TARGET_CHANNEL_ID = -100318249320 # 43-MAKTAB kanali (ID oldiga -100 qo'shiladi)
LOG_CHANNEL_ID = -1001849772346   # Nazorat tekshirish kanali

# Ovozlar bazasi (Xotirada)
likes_db = {}

# --- FUNKSIYALAR ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id in ADMINS:
        await update.message.reply_text(
            "🏫 **43-MAKTAB Ovoz Nazorat Botiga xush kelibsiz!**\n\n"
            "Menga tadbir uchun rasm yoki matn yuboring. "
            "Men unga ❤️ tugmasini qo'shaman. Uni faqat belgilangan kanalga yuborishingiz mumkin."
        )
    else:
        await update.message.reply_text("👋 Salom! Men maktab tadbirlari uchun maxsus ovoz berish botiman.")

async def create_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin yuborgan xabarni qabul qilish va tugma qo'shish"""
    if update.effective_user.id not in ADMINS: return

    keyboard = [[InlineKeyboardButton("❤️ Ovoz berish", callback_data="vote_active")]]
    
    # Adminga postni qaytarish (Forward qilish uchun)
    await update.message.reply_text(
        "✅ Post tayyorlandi! Uni 43-maktab kanaliga forward qiling.\n"
        "Ovoz berish boshlanishi bilan nazorat kanaliga ma'lumotlar boradi.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def vote_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ovoz berish va hisobot yuborish logikasi"""
    query = update.callback_query
    user = query.from_user
    msg_id = query.message.message_id
    
    # Xabar bazasini tekshirish
    if msg_id not in likes_db:
        likes_db[msg_id] = set()

    # Nakrutkaga qarshi: Bir marta ovoz berish
    if user.id in likes_db[msg_id]:
        await query.answer("Siz ushbu xabarga ovoz berib bo'lgansiz! 😊", show_alert=True)
        return

    # Ovozni qabul qilish
    likes_db[msg_id].add(user.id)
    count = len(likes_db[msg_id])

    # Tugmani yangilash
    keyboard = [[InlineKeyboardButton(f"❤️ {count}", callback_data="vote_active")]]
    try:
        await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))
    except: pass

    await query.answer("Ovozingiz qabul qilindi! 🤩")

    # --- NAZORAT KANALIGA HISOBOT ---
    # User haqida ma'lumot (Soxta ovozni aniqlash uchun)
    user_link = f"[{user.full_name}](tg://user?id={user.id})"
    report = (
        f"📩 **Yangi ovoz berildi!**\n\n"
        f"👤 **Foydalanuvchi:** {user_link}\n"
        f"🆔 **User ID:** `{user.id}`\n"
        f"📊 **Hozirgi jami ovozlar:** `{count}`\n"
        f"🏫 **Maktab:** 43-Maktab Samarqand tumani"
    )
    
    try:
        await context.bot.send_message(chat_id=LOG_CHANNEL_ID, text=report, parse_mode=ParseMode.MARKDOWN)
    except Exception as e:
        logging.error(f"Nazorat kanaliga yuborishda xato: {e}")

def main():
    if not TOKEN: return
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(vote_callback, pattern="vote_active"))
    
    # Adminlardan post qabul qilish
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & filters.User(ADMINS), create_post))

    print("43-maktab boti ishga tushdi...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()