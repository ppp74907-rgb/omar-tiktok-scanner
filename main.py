import os
import re
import html
import logging
import httpx
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
log = logging.getLogger("omar-tiktok-scanner")

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TIKWM_URL = "https://www.tikwm.com/api/user/info"

def clean_username(value: str) -> str:
    value = value.strip()
    value = re.sub(r"^https?://(www\.)?tiktok\.com/@", "", value, flags=re.I)
    value = value.split("?")[0].strip().strip("/")
    if value.startswith("@"):
        value = value[1:]
    if not re.fullmatch(r"[A-Za-z0-9._]{2,24}", value):
        raise ValueError("أرسل اسم مستخدم صحيحاً مثل @username")
    return value

def safe(value):
    return html.escape(str(value if value not in (None, "") else "غير متاح"))

async def fetch_profile(username: str):
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        response = await client.get(TIKWM_URL, params={"unique_id": username})
        response.raise_for_status()
        payload = response.json()

    if payload.get("code") not in (0, "0", None):
        raise RuntimeError(payload.get("msg") or "تعذر العثور على الحساب.")
    data = payload.get("data") or {}
    user = data.get("user") or {}
    stats = data.get("stats") or {}
    if not user and not stats:
        raise RuntimeError("لم تتوفر بيانات عامة لهذا الحساب.")
    return user, stats

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "مرحباً بك في OMAR TIKTOK SCANNER 🔎\n\n"
        "أرسل اسم مستخدم تيك توك مثل:\n"
        "@username\n\n"
        "سأعرض البيانات العامة المتاحة فقط. لا يمكن للبوت كشف الموقع المباشر "
        "أو رقم الهاتف أو البيانات الخاصة."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

async def analyze(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.message.text or ""
    try:
        username = clean_username(raw)
    except ValueError as exc:
        await update.message.reply_text(str(exc))
        return

    status = await update.message.reply_text("⏳ جارٍ البحث عن المعلومات العامة...")
    try:
        user, stats = await fetch_profile(username)
        nickname = user.get("nickname") or user.get("unique_id") or username
        unique_id = user.get("unique_id") or username
        signature = user.get("signature") or "غير متاح"
        verified = "نعم" if user.get("verified") else "لا"
        private = "نعم" if user.get("private") else "لا"

        followers = stats.get("follower_count", "غير متاح")
        following = stats.get("following_count", "غير متاح")
        likes = stats.get("heart_count", stats.get("total_favorited", "غير متاح"))
        videos = stats.get("video_count", "غير متاح")

        text = (
            "📊 <b>تقرير حساب تيك توك</b>\n\n"
            f"👤 الاسم: <b>{safe(nickname)}</b>\n"
            f"🆔 اليوزر: <code>@{safe(unique_id)}</code>\n"
            f"📝 النبذة: {safe(signature)}\n"
            f"✔️ موثق: {verified}\n"
            f"🔒 حساب خاص: {private}\n\n"
            "📈 <b>الإحصائيات العامة</b>\n"
            f"👥 المتابعون: <b>{safe(followers)}</b>\n"
            f"➡️ يتابع: <b>{safe(following)}</b>\n"
            f"❤️ الإعجابات: <b>{safe(likes)}</b>\n"
            f"🎬 الفيديوهات: <b>{safe(videos)}</b>\n\n"
            f"🔗 <a href=\"https://www.tiktok.com/@{html.escape(unique_id, quote=True)}\">فتح الحساب على تيك توك</a>\n\n"
            "ℹ️ البيانات من مصدر خارجي وقد تكون غير مكتملة أو متأخرة. "
            "لا يكشف هذا التقرير الموقع الجغرافي الدقيق أو المعلومات الخاصة."
        )
        await status.edit_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
    except httpx.HTTPError:
        await status.edit_text("تعذر الاتصال بمصدر البيانات حالياً. حاول مرة أخرى لاحقاً.")
    except Exception as exc:
        log.warning("Profile lookup failed: %s", exc)
        await status.edit_text("لم أتمكن من جلب بيانات هذا الحساب. تأكد من اليوزر أو حاول لاحقاً.")

def main():
    if not TOKEN:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN in the hosting service environment.")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, analyze))
    log.info("Bot is starting...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
