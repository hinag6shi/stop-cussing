"""Telegram user-bot that replaces configured profanity in outgoing messages."""

from __future__ import annotations

import asyncio
import logging
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient, events
from telethon.errors import FloodWaitError, MessageNotModifiedError

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def required_int(name: str) -> int:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Не задана переменная {name}. Скопируйте .env.example в .env.")
    try:
        return int(value)
    except ValueError as exc:
        raise RuntimeError(f"Переменная {name} должна быть целым числом.") from exc


API_ID = required_int("TG_API_ID")
API_HASH = os.getenv("TG_API_HASH", "").strip()
if not API_HASH:
    raise RuntimeError("Не задана переменная TG_API_HASH.")
SESSION_NAME = os.getenv("TG_SESSION_NAME", "stop_cussing").strip() or "stop_cussing"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
WORDS_FILE = Path(os.getenv("PROFANITY_FILE", str(BASE_DIR / "profanity.txt")))
ENGLISH_WORDS_FILE = Path(
    os.getenv("PROFANITY_EN_FILE", str(BASE_DIR / "profanity_en.txt"))
)

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("stop_cussing")


def load_patterns(path: Path) -> list[re.Pattern[str]]:
    if not path.is_file():
        raise RuntimeError(f"Файл словаря не найден: {path}")
    words = [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    # Longest first avoids partial matches when entries overlap. Word boundaries
    # keep entries such as "хуй" from matching inside unrelated words.
    words.sort(key=len, reverse=True)
    return [re.compile(rf"(?<!\w)(?:{re.escape(word)})(?!\w)", re.IGNORECASE) for word in words]


PATTERNS = load_patterns(WORDS_FILE) + load_patterns(ENGLISH_WORDS_FILE)
client = TelegramClient(str(BASE_DIR / SESSION_NAME), API_ID, API_HASH)


@client.on(events.NewMessage(outgoing=True))
async def replace_profanity(event: events.NewMessage.Event) -> None:
    message = event.message
    text = message.message
    if not text or not PATTERNS:
        return

    cleaned = text
    for pattern in PATTERNS:
        cleaned = pattern.sub("МЯУ", cleaned)
    if cleaned == text:
        return

    try:
        await message.edit(cleaned)
        log.info("Отредактировано исходящее сообщение %s", message.id)
    except MessageNotModifiedError:
        pass
    except FloodWaitError as exc:
        log.warning("Telegram попросил подождать %s секунд перед редактированием", exc.seconds)
    except Exception:
        log.exception("Не удалось отредактировать сообщение %s", message.id)


async def main() -> None:
    await client.start()
    me = await client.get_me()
    log.info("User-bot запущен для аккаунта %s", getattr(me, "username", None) or me.id)
    await client.run_until_disconnected()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Остановка по Ctrl+C")
