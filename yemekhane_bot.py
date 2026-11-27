
import os
import sqlite3
import random
from datetime import datetime
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
DB_PATH = os.getenv("DB_PATH", "yemekhane.db")

KISILER = [
    "Serkan", "Faruk", "Coşkun", "Metin",
    "Mitahat", "Taylan", "Cüneyt Binici",
    "Fulya", "Güven", "Kemal", "Aslıhan",
    "Cüneyt Gürer"
]

db = sqlite3.connect(DB_PATH)
db.execute("""
CREATE TABLE IF NOT EXISTS draws (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    round_no INTEGER,
    name TEXT,
    date TEXT
)
""")
db.execute("""
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
)
""")
db.commit()


def get_setting(key, default="1"):
    row = db.execute(
        "SELECT value FROM settings WHERE key=?", (key,)
    ).fetchone()
    return row[0] if row else default


def set_setting(key, value):
    db.execute(
        "INSERT OR REPLACE INTO settings VALUES (?, ?)",
        (key, str(value))
    )
    db.commit()


def admin_only(update):
    return update.effective_user and update.effective_user.id == ADMIN_ID


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🍽️ YEMEKHANE KURA BOTU\n\n"
        "/kura - Kura çek\n"
        "/liste - Kalan kişileri gör\n"
        "/gecmis - Kura geçmişi\n"
        "/durum - Kura durumu"
    )


async def kura(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not admin_only(update):
        await update.message.reply_text("⛔ Bu komut sadece yöneticide kullanılabilir.")
        return

    round_no = int(get_setting("round", "1"))

    rows = db.execute(
        "SELECT name FROM draws WHERE round_no=?",
        (round_no,)
    ).fetchall()

    cekilenler = {row[0] for row in rows}
    kalanlar = [k for k in KISILER if k not in cekilenler]

    if not kalanlar:
        son = get_setting("last_winner", "")
        round_no += 1
        set_setting("round", round_no)
        kalanlar = [k for k in KISILER if k != son]

    secilen = random.SystemRandom().choice(kalanlar)

    db.execute(
        "INSERT INTO draws (round_no, name, date) VALUES (?, ?, ?)",
        (round_no, secilen, datetime.now().strftime("%d.%m.%Y %H:%M"))
    )
    db.commit()

    set_setting("last_winner", secilen)

    kalan_sayi = len(kalanlar) - 1

    await update.message.reply_text(
        "🎲 YEMEKHANE KURASI 🎲\n\n"
        f"🏆 ALIŞVERİŞ SORUMLUSU:\n\n"
        f"🌟 {secilen.upper()} 🌟\n\n"
        f"📋 Kalan kişi: {kalan_sayi}\n"
        "Bu tur seçilen kişi tekrar kuraya giremez."
    )


async def liste(update: Update, context: ContextTypes.DEFAULT_TYPE):
    round_no = int(get_setting("round", "1"))
    rows = db.execute(
        "SELECT name FROM draws WHERE round_no=?", (round_no,)
    ).fetchall()

    cekilenler = {row[0] for row in rows}
    kalanlar = [k for k in KISILER if k not in cekilenler]

    mesaj = "📋 KURAYA KALANLAR\n\n"
    mesaj += "\n".join(
        f"{i}. {isim}" for i, isim in enumerate(kalanlar, 1)
    ) if kalanlar else "Bu turdaki herkes seçildi!"

    await update.message.reply_text(mesaj)


async def gecmis(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db.execute(
        "SELECT round_no, name, date FROM draws ORDER BY id DESC LIMIT 30"
    ).fetchall()

    if not rows:
        await update.message.reply_text("Henüz kura çekilmedi.")
        return

    mesaj = "📜 KURA GEÇMİŞİ\n\n"
    for tur, isim, tarih in rows:
        mesaj += f"Tur {tur}: {isim} – {tarih}\n"

    await update.message.reply_text(mesaj)


async def durum(update: Update, context: ContextTypes.DEFAULT_TYPE):
    round_no = int(get_setting("round", "1"))
    count = db.execute(
        "SELECT COUNT(*) FROM draws WHERE round_no=?", (round_no,)
    ).fetchone()[0]

    await update.message.reply_text(
        f"🍽️ KURA DURUMU\n\n"
        f"Toplam kişi: 12\n"
        f"Bu tur seçilen: {count}\n"
        f"Kalan: {12-count}\n"
        f"Tur: {round_no}"
    )


def main():
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("kura", kura))
    app.add_handler(CommandHandler("liste", liste))
    app.add_handler(CommandHandler("gecmis", gecmis))
    app.add_handler(CommandHandler("durum", durum))

    print("Yemekhane Kura Botu çalışıyor!")
    app.run_polling()


if __name__ == "__main__":
    main()
