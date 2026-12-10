# Telegram Automate

A private Telegram administration bot for authorized channel conversion workflows.

**Status: early foundation. Conversion and publishing workers are not implemented. Routes are saved disabled.**

## Setup

Requires Python 3.12, a BotFather token, your numeric Telegram user ID, and Telegram API credentials from my.telegram.org.

```sh
git clone https://github.com/Bibinkvr/telegram-automate.git
cd telegram-automate
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in the environment file privately. Run `python -m app.login` on a trusted terminal to authorize your own Telegram account. Then run `python -m app.main`. Open your admin bot privately and send /start. The /login command reports authorization status; it never requests passwords or OTPs in chat.

## Admin commands

| Command | Purpose |
|---|---|
| /list | View registry |
| /add source @channel | Register source |
| /add destination @channel | Register destination |
| /add converter @bot | Register converter |
| /edit ID label | Update display label |
| /disable ID | Disable record |
| /enable ID | Enable record |
| /delete ID | Archive record |
| /route SOURCE_ID DEST_ID CONVERTER_ID | Create disabled mapping |
| /routes | View mappings |
| /status | Queue counts |
| /login | Account status |

## Architecture

- app/main.py: admin commands and startup
- app/database.py: SQLite WAL registry, route and job schema
- app/filters.py: preliminary domain allowlist and promotion filter
- app/login.py: local account authorization

## Required next steps

Implement inline dashboard, complete route CRUD, historical and live scanners, durable conversion worker, exact reply correlation, shared converter limits, content deduplication, deletion reconciliation, audit logging and integration tests. Converter responses must be verified before any publishing is enabled. Never publish raw posts or redirect jobs to other destinations. Only process channels and content you have permission to redistribute.

Keep .env and data/ private; the session file grants account access. Do not commit it. Actual converter formats and quotas remain unverified.
