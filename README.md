# OMAR TIKTOK SCANNER

Telegram bot that displays selected publicly available TikTok profile information.

## Features
- Accepts a TikTok username (for example `@username`)
- Displays public profile name, bio, verification/private flags and available counts
- Does not attempt to reveal private data, phone numbers, precise location, or account credentials

## Deploy on Render
1. Push these files to a GitHub repository.
2. In Render, create **New + → Background Worker** and connect this repository.
3. Runtime: Python.
4. Build command: `pip install -r requirements.txt`
5. Start command: `python main.py`
6. Add an environment variable:
   - Key: `TELEGRAM_BOT_TOKEN`
   - Value: your NEW BotFather token (keep it secret; never commit it to GitHub).
7. Create the worker.

Background workers on Render may require a paid plan. Check the current price before creating the service.

## Important
The profile lookup uses a third-party public-data endpoint (TikWM). Availability, fields and rate limits can change. Data may be incomplete or delayed. Do not use it to infer someone's precise location or obtain private information.
