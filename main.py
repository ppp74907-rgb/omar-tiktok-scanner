import os
import re
import html
import logging
import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("omar-tiktok-scanner")

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
BASE_URL = os.environ["RENDER_EXTERNAL_URL"].rstrip("/")
BOT_API = f"https://api.telegram.org/bot{TOKEN}"
TIKWM_URL = "https://www.tikwm.com/api/user/info"

app = FastAPI(title="OMAR TIKTOK SCANNER")

def clean_username(value: str) -> str:
    value = value.strip()
    value = re.sub(r"^https?://(www\\.)?tiktok\\.com/@", "", value, flags=re.I)
    value = value.split("?")[0].strip().strip("/")
    if value.startswith("@"):
        value = value[1:]
    if not re.fullmatch(r"[A-Za-z0-9._]{2,24}", value):
        raise ValueError("أرسل اسم مستخدم صحيحاً مثل @username")
    return value

def safe(value):
    return html.escape(str(value if value not in (None, "") else "غير متاح"))

async def telegram(method: str, data: dict):
    async with httpx.AsyncClient(timeout=25) as client:
        response = await client.post(f"{BOT_API}/{method}", json=data)
        response.raise_for_status()
        result = response.json()
        if not result.get("ok"):
            raise RuntimeError(result.get("description", "Telegram API error"))
        return result.get("result")

async def send_message(chat_id: int, text: str):
    await telegram("sendMessage", {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    })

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

@app.on_event("startup")
async def register_webhook():
    await telegram("setWebhook", {
        "url": f"{BASE_URL}/telegram",
        "secret_token": WEBHOOK_SECRET,
        "allowed_updates": ["message"]
    })
    log.info("Webhook registered")

@app.get("/")
async def home():
    return {"status": "ok", "bot": "OMAR TIKTOK SCANNER"}

@app.post("/telegram")
async def webhook(request: Request):
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Forbidden")

    update = await request.json()
    message = update.get("message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = (message.get("text") or "").strip()

    if not chat_id or not text:
        return JSONResponse({"ok": True})

    if text.startswith("/start") or text.startswith("/help"):
        await send_message(chat_id,
            "مرحباً بك في <b>OMAR TIKTOK SCANNER</b> 🔎\\n\\n"
            "أرسل اسم مستخدم تيك توك مثل <code>@username</code> "
            "للحصول على البيانات العامة المتاحة.\\n\\n"
            "لا يستطيع البوت كشف الموقع المباشر أو رقم الهاتف أو البيانات الخاصة."
        )
        return {"ok": True}

    try:
        username = clean_username(text)
    except ValueError as exc:
        await send_message(chat_id, safe(exc))
        return {"ok": True}

    await send_message(chat_id, "⏳ جارٍ البحث عن المعلومات العامة...")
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

        report = (
            "📊 <b>تقرير حساب تيك توك</b>\\n\\n"
            f"👤 الاسم: <b>{safe(nickname)}</b>\\n"
            f"🆔 اليوزر: <code>@{safe(unique_id)}</code>\\n"
            f"📝 النبذة: {safe(signature)}\\n"
            f"✔️ موثق: {verified}\\n"
            f"🔒 حساب خاص: {private}\\n\\n"
            "📈 <b>الإحصائيات العامة</b>\\n"
            f"👥 المتابعون: <b>{safe(followers)}</b>\\n"
            f"➡️ يتابع: <b>{safe(following)}</b>\\n"
            f"❤️ الإعجابات: <b>{safe(likes)}</b>\\n"
            f"🎬 الفيديوهات: <b>{safe(videos)}</b>\\n\\n"
            f"🔗 <a href=\\"https://www.tiktok.com/@{html.escape(unique_id, quote=True)}\\">فتح الحساب على تيك توك</a>\\n\\n"
            "ℹ️ البيانات عامة وقد تكون غير مكتملة أو متأخرة. لا يكشف التقرير الموقع الجغرافي الدقيق أو المعلومات الخاصة."
        )
        await send_message(chat_id, report)
    except Exception as exc:
        log.warning("Profile lookup failed: %s", exc)
        await send_message(chat_id, "لم أتمكن من جلب بيانات هذا الحساب حالياً. تأكد من اليوزر أو حاول لاحقاً.")

    return {"ok": True}
