# TAS PREDICT Telegram bot

## What it does
- Receives Telegram dice messages (`🎲`) in groups where the bot is added and group privacy is disabled.
- Stores the dice face value and provides `/stats` and `/last`.
- It does **not** predict random dice reliably. Frequencies are descriptive only.

## Deploy on Render
Create a **Background Worker** (not a Web Service) connected to this GitHub repository.

- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `python main.py`
- Environment variable: `BOT_TOKEN` = your bot token (add it only in Render Environment, never in GitHub).

SQLite data is local to the worker and may be lost when the service is recreated/redeployed. For durable history, attach a persistent disk or use a managed database.

## Telegram setup
1. Add the bot to the group.
2. In BotFather, set `/setprivacy` to **Disable** for this bot.
3. Send a new Telegram dice message in the group.
4. Use `/stats` or `/last` in the group.

The bot cannot read old messages sent before it was added or before it was configured.
