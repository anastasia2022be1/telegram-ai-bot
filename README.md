# Telegram AI Bot

Minimal Telegram bot using `aiogram` and the OpenAI API.

## Tech stack

- Python 3.11+
- `aiogram` 3.x for asynchronous Telegram bot handling
- Official `openai` Python SDK for model integration
- `python-dotenv` for local configuration

This stack is practical because it is async by default, small enough to deploy easily, and keeps the bot logic simple to evolve.

## Architecture overview

1. Telegram sends updates to the bot through long polling.
2. `aiogram` routes incoming messages to the text message handler.
3. The handler loads recent per-user conversation history from the session store.
4. The bot sends the system prompt and message history to the OpenAI chat completion API.
5. The generated reply is stored in the session history and sent back to Telegram.

## Project structure

```text
telegram-ai-bot/
|- app.py
|- requirements.txt
|- .env.example
`- README.md
```

## Setup

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS / Linux:

```bash
cp .env.example .env
```

Then fill in:

- `TELEGRAM_BOT_TOKEN`
- `OPENAI_API_KEY`
- Optional: `OPENAI_MODEL`
- Optional: `SYSTEM_PROMPT`
- Optional: `MAX_HISTORY_MESSAGES`

### 4. Run the bot

```bash
python app.py
```

## Notes

- This implementation uses in-memory session storage for simplicity.
- For production persistence and multi-instance deployments, replace the session store with Redis or a database.
- Long polling is suitable for local development and small deployments. Move to a webhook later if needed.
