# OMAR TIKTOK SCANNER — free webhook deployment

This version uses Telegram webhooks and is designed for a free Render **Web Service** (not Background Worker).

## GitHub files
- `main.py`
- `requirements.txt`

## Render setup
1. In Render choose **New + → Web Service**.
2. Connect the GitHub repository `omar-tiktok-scanner`.
3. Runtime: Python.
4. Build command: `pip install -r requirements.txt`
5. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
6. Select the **Free** instance.
7. Add these environment variables:
   - `TELEGRAM_BOT_TOKEN`: your current BotFather token
   - `WEBHOOK_SECRET`: a random secret string (letters/numbers, 30+ characters)
   - `RENDER_EXTERNAL_URL`: Render provides this automatically for web services; if it is not present, set it to the service's HTTPS URL.
8. Deploy. On startup the app registers its Telegram webhook automatically.

## Free plan caveat
Render free web services spin down after 15 minutes without inbound traffic and take about a minute to wake up. The first Telegram reply after sleeping may therefore be delayed. Free service hours and bandwidth limits apply.

## Privacy and data
The bot only displays publicly available profile fields returned by the external lookup endpoint. It cannot reveal a person's precise location, phone number, private messages, or private account data. The TikWM endpoint is a third-party service; availability and fields may change.
