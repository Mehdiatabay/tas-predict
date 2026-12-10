import os
import sqlite3
import logging
from datetime import datetime, timezone

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = os.environ.get("BOT_TOKEN")
DB_PATH = os.environ.get("DB_PATH", "tas_predict.db")

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("tas-predict")


def init_db():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS rolls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                user_name TEXT,
                value INTEGER NOT NULL,
                emoji TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        con.execute("CREATE INDEX IF NOT EXISTS idx_rolls_chat ON rolls(chat_id, id)")


def save_roll(chat_id, user_name, value, emoji):
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO rolls(chat_id,user_name,value,emoji,created_at) VALUES(?,?,?,?,?)",
            (chat_id, user_name, value, emoji, datetime.now(timezone.utc).isoformat()),
        )


def get_stats(chat_id, limit=200):
    with sqlite3.connect(DB_PATH) as con:
        rows = con.execute(
            "SELECT value FROM rolls WHERE chat_id=? ORDER BY id DESC LIMIT ?",
            (chat_id, limit),
        ).fetchall()
        total = con.execute(
            "SELECT COUNT(*) FROM rolls WHERE chat_id=?", (chat_id,)
        ).fetchone()[0]
    values = [r[0] for r in rows]
    counts = {n: values.count(n) for n in range(1, 7)}
    return total, values, counts


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "سلام! من TAS PREDICT هستم 🎲\n"
        "تاس‌های تلگرامی این گروه را پس از اضافه‌شدن ثبت می‌کنم.\n\n"
        "/stats - آمار ۲۰۰ تاس اخیر\n"
        "/last - آخرین ۱۰ نتیجه\n"
        "/help - راهنما\n\n"
        "توجه: تاس تصادفی است؛ آمار گذشته نتیجه بعدی را تضمین نمی‌کند."
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    total, values, counts = get_stats(chat.id)
    recent_n = len(values)
    if not recent_n:
        await update.effective_message.reply_text(
            "هنوز تاسی در این گروه ثبت نشده. یک تاس 🎲 بفرست."
        )
        return
    lines = [f"آمار {recent_n} تاس اخیر از مجموع {total} تاس ثبت‌شده:"]
    for n in range(1, 7):
        pct = counts[n] / recent_n * 100
        lines.append(f"{n}: {counts[n]} بار ({pct:.1f}٪)")
    lines.append("\nاین‌ها فقط فراوانی گذشته‌اند، نه پیش‌بینی قطعی.")
    await update.effective_message.reply_text("\n".join(lines))


async def last(update: Update, context: ContextTypes.DEFAULT_TYPE):
    _, values, _ = get_stats(update.effective_chat.id, limit=10)
    if not values:
        await update.effective_message.reply_text("هنوز نتیجه‌ای ثبت نشده.")
        return
    await update.effective_message.reply_text(
        "۱۰ نتیجه آخر (جدید به قدیم): " + "، ".join(map(str, values))
    )


async def capture_dice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    if not msg or not msg.dice:
        return
    user = msg.from_user
    user_name = user.full_name if user else "ناشناس"
    save_roll(msg.chat_id, user_name, msg.dice.value, msg.dice.emoji)
    log.info("Captured dice: chat=%s value=%s emoji=%s", msg.chat_id, msg.dice.value, msg.dice.emoji)


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing")
    init_db()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("last", last))
    app.add_handler(MessageHandler(filters.Dice.ALL, capture_dice))
    log.info("TAS PREDICT is starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
