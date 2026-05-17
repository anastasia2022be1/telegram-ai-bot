import asyncio
import logging
import os
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from dotenv import load_dotenv
from openai import AsyncOpenAI


load_dotenv()


def get_env(name: str, default: str | None = None) -> str:
    value = os.getenv(name, default)
    if value is None or value == "":
        raise ValueError(f"Missing required environment variable: {name}")
    return value


BOT_TOKEN = get_env("TELEGRAM_BOT_TOKEN")
OPENAI_API_KEY = get_env("OPENAI_API_KEY")
OPENAI_MODEL = get_env("OPENAI_MODEL", "gpt-4o-mini")
SYSTEM_PROMPT = get_env(
    "SYSTEM_PROMPT",
    "You are a helpful, concise Telegram AI assistant.",
)
MAX_HISTORY_MESSAGES = int(get_env("MAX_HISTORY_MESSAGES", "12"))


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("telegram_ai_bot")


@dataclass
class UserSession:
    messages: Deque[dict] = field(
        default_factory=lambda: deque(maxlen=MAX_HISTORY_MESSAGES)
    )


class SessionStore:
    """
    In-memory session storage keyed by Telegram user ID.
    Replace with Redis or a database if persistent history is required.
    """

    def __init__(self) -> None:
        self._sessions: Dict[int, UserSession] = {}

    def get_session(self, user_id: int) -> UserSession:
        if user_id not in self._sessions:
            self._sessions[user_id] = UserSession()
        return self._sessions[user_id]

    def append_user_message(self, user_id: int, content: str) -> None:
        session = self.get_session(user_id)
        session.messages.append({"role": "user", "content": content})

    def append_assistant_message(self, user_id: int, content: str) -> None:
        session = self.get_session(user_id)
        session.messages.append({"role": "assistant", "content": content})

    def build_messages(self, user_id: int, latest_user_message: str) -> List[dict]:
        session = self.get_session(user_id)
        history = list(session.messages)
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            *history,
            {"role": "user", "content": latest_user_message},
        ]


class AIService:
    def __init__(self, api_key: str, model: str) -> None:
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model

    async def generate_reply(self, messages: List[dict]) -> str:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
        )
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("Model returned an empty response.")
        return content.strip()


session_store = SessionStore()
ai_service = AIService(api_key=OPENAI_API_KEY, model=OPENAI_MODEL)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


@dp.message(CommandStart())
async def handle_start(message: Message) -> None:
    await message.answer(
        "Hello. Send me a message and I will reply with AI-generated answers."
    )


@dp.message(F.text)
async def handle_text_message(message: Message) -> None:
    if message.from_user is None:
        logger.warning("Received message without from_user metadata.")
        return

    user_id = message.from_user.id
    user_text = (message.text or "").strip()

    if not user_text:
        await message.answer("Please send a text message.")
        return

    logger.info("Incoming message from user_id=%s", user_id)

    try:
        await bot.send_chat_action(message.chat.id, "typing")

        model_messages = session_store.build_messages(
            user_id=user_id,
            latest_user_message=user_text,
        )
        reply_text = await ai_service.generate_reply(model_messages)

        session_store.append_user_message(user_id, user_text)
        session_store.append_assistant_message(user_id, reply_text)

        await message.answer(reply_text)
        logger.info("Replied successfully to user_id=%s", user_id)

    except Exception as exc:
        logger.exception("Failed to process message for user_id=%s: %s", user_id, exc)
        await message.answer(
            "Sorry, something went wrong while generating the response. Please try again."
        )


@dp.message()
async def handle_unsupported_message(message: Message) -> None:
    await message.answer("I currently support text messages only.")


async def main() -> None:
    logger.info("Starting Telegram AI bot")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")
