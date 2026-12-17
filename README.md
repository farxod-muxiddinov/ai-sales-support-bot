# AI Sales & Support Telegram Bot

A Telegram bot that answers customer questions with AI, in **Uzbek, Russian and English**, using only your company's own information, and turns conversations into **leads** for your team.

Built with **Python, aiogram 3 and the Claude API**. The demo is set up for a fictional dental clinic, *Lumo Dental*. Swap the files in `knowledge/` and it works for any business: clinics, shops, schools, salons, real estate, delivery.

![Cover](portfolio/cover.png)

## Real conversations with the demo bot

| Grounded answers | Booking + admin alert | Russian |
|---|---|---|
| ![English answers](portfolio/chat_en_ai.png) | ![Booking form](portfolio/chat_en_booking.png) | ![Russian chat](portfolio/chat_ru.png) |

## What it does

| For customers | For the business |
|---|---|
| Ask anything in their own words, any time of day | Fewer repeated questions for the staff |
| Answers in Uzbek, Russian or English | Every booking request lands in the admins' Telegram instantly |
| One-tap "Book a visit" form with phone sharing | `/stats`: users, AI questions and leads |
| Quick buttons for prices and contacts | `/leads`: all leads as a CSV that opens in Excel |

**Answers stay grounded.** The AI is instructed to answer only from the knowledge base, and it says so when it doesn't know instead of inventing prices or promises.

## How it works

```
Customer ─► Telegram ─► aiogram router ─┬─► /start, language, cancel
                                        ├─► Booking form (FSM) ─► SQLite ─► admin notification
                                        ├─► Admin commands (/stats, /leads)
                                        └─► Free text ─► Claude API + knowledge base ─► answer
```

- **Knowledge base**: plain Markdown files in `knowledge/`. No database or vector store to maintain; the business edits a text file.
- **Prompt caching**: the knowledge base is sent as a cached, unchanging system prompt, which lowers the cost and latency of every repeated question.
- **Conversation memory**: the last few turns per user, so follow-up questions ("and for children?") make sense.
- **Safety and cost control**: per-user rate limit, input length caps, refusal handling, and server-side model fallback.
- **Storage**: SQLite (users, leads, question log). No extra services to run.

## Project structure

```
bot/
  main.py           entry point, wiring
  config.py         settings from .env
  ai.py             Claude client, system prompt, history
  db.py             SQLite storage, stats, CSV export
  i18n.py           all texts in uz / ru / en
  keyboards.py      reply and inline keyboards
  validators.py     phone and text checks
  throttle.py       per-user rate limit
  handlers/
    common.py       /start, language, cancel
    leads.py        booking form + admin notifications
    admin.py        /stats, /leads
    chat.py         AI answers (catch-all, registered last)
knowledge/          the business information the bot answers from
tests/              23 offline tests (no network needed)
tools/tester/       end-to-end test: a real Telegram account chats with the live bot
tools/render_portfolio.py   builds the chat images above from a recorded run
```

## Run it

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the token.
2. Get Claude API access at [platform.claude.com](https://platform.claude.com). For local runs you can also sign in with `ant auth login` instead of an API key.
3. Configure and start:

```bash
cp .env.example .env        # then fill in BOT_TOKEN, ANTHROPIC_API_KEY, ADMIN_IDS
python -m venv .venv
.venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m bot.main
```

Your Telegram user ID (for `ADMIN_IDS`) can be found with [@userinfobot](https://t.me/userinfobot).

### With Docker

```bash
docker compose up -d --build
```

The database is kept in a Docker volume; the `knowledge/` folder is mounted, so you can edit the business information and restart without rebuilding.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests run the real aiogram dispatcher against a fake Telegram connection and a fake AI client: the booking flow, admin-only access, admin notifications, the database, phone validation, translations, and the history rules of the AI client.

**Live end-to-end test.** `tools/tester/e2e.py` logs in as a separate Telegram test account (Telethon) and runs 24 scenarios against the running bot: menus, grounded answers, an off-topic question, a question the knowledge base can't answer, the booking form with a bad phone number, admin commands and all three languages. Run `setup_tester.bat` once to log in, then `python tools/tester/e2e.py`.

## Customizing

- **Your business**: edit or replace the files in `knowledge/`. The line `Company: <name>` sets the name the bot uses.
- **Texts and buttons**: `bot/i18n.py`. Add a language by adding one more key to each entry.
- **AI behaviour**: the rules are in `SYSTEM_TEMPLATE` in `bot/ai.py`.
- **Model and cost**: `CLAUDE_MODEL` and `CLAUDE_EFFORT` in `.env`.

## Possible extensions

Google Sheets or CRM sync for leads (amoCRM, Bitrix24), online booking with a real schedule, payments (Click, Payme), voice messages, a web admin dashboard, WhatsApp or Instagram channels.
