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
configured_sessions = os.getenv("TG_SESSION_NAMES", "").strip()
SESSION_NAMES = (
    [name.strip() for name in configured_sessions.split(",") if name.strip()]
    if configured_sessions
    else [SESSION_NAME]
)
if len(set(SESSION_NAMES)) != len(SESSION_NAMES):
    raise RuntimeError("В TG_SESSION_NAMES указаны повторяющиеся имена сессий.")
SESSION_DIR = Path(os.getenv("TG_SESSION_DIR", str(BASE_DIR)))
if not SESSION_DIR.is_absolute():
    SESSION_DIR = BASE_DIR / SESSION_DIR
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
configured_word_files = os.getenv("PROFANITY_FILES", "").strip()
if configured_word_files:
    WORD_FILES = [Path(name.strip()) for name in configured_word_files.split(",") if name.strip()]
else:
    # Keep compatibility with the earlier one-Russian/one-English settings.
    WORD_FILES = [
        Path(os.getenv("PROFANITY_FILE", str(BASE_DIR / "profanity.txt"))),
        Path(os.getenv("PROFANITY_EN_FILE", str(BASE_DIR / "profanity_en.txt"))),
    ]
WORD_FILES = [path if path.is_absolute() else BASE_DIR / path for path in WORD_FILES]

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


PATTERNS: list[re.Pattern[str]] = []
loaded_files: set[Path] = set()
for word_file in WORD_FILES:
    resolved_file = word_file.resolve()
    if resolved_file in loaded_files:
        continue
    loaded_files.add(resolved_file)
    PATTERNS.extend(load_patterns(resolved_file))


def attach_message_handler(client: TelegramClient, account_id: int, account_label: str) -> None:
    @client.on(events.NewMessage())
    async def replace_profanity(event: events.NewMessage.Event) -> None:
        message = event.message
        # Telegram marks Saved Messages as incoming in some update shapes.
        is_saved_message = message.chat_id == account_id and message.sender_id == account_id
        if not message.out and not is_saved_message:
            return

        text = message.message
        log.info(
            "Аккаунт %s: получено исходящее сообщение id=%s, длина=%s",
            account_label,
            message.id,
            len(text or ""),
        )
        if not text or not PATTERNS:
            return

        cleaned = text
        replacements = 0
        for pattern in PATTERNS:
            cleaned, count = pattern.subn("МЯУ", cleaned)
            replacements += count
        if cleaned == text:
            return

        log.info(
            "Аккаунт %s: найдено совпадений %s; редактирую сообщение id=%s",
            account_label,
            replacements,
            message.id,
        )
        try:
            await message.edit(cleaned)
            log.info("Аккаунт %s: сообщение %s отредактировано", account_label, message.id)
        except MessageNotModifiedError:
            pass
        except FloodWaitError as exc:
            log.warning(
                "Аккаунт %s: Telegram попросил подождать %s секунд перед редактированием",
                account_label,
                exc.seconds,
            )
        except Exception:
            log.exception("Аккаунт %s: не удалось отредактировать сообщение %s", account_label, message.id)


async def main() -> None:
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    clients: list[TelegramClient] = []
    try:
        for session_name in SESSION_NAMES:
            session_path = Path(session_name)
            if not session_path.is_absolute():
                session_path = SESSION_DIR / session_path
            client = TelegramClient(str(session_path), API_ID, API_HASH)
            clients.append(client)
            await client.start()
            me = await client.get_me()
            attach_message_handler(client, me.id, getattr(me, "username", None) or str(me.id))
            log.info(
                "User-bot запущен для аккаунта %s (сессия %s); загружено слов: %s из %s файлов",
                getattr(me, "username", None) or me.id,
                session_name,
                len(PATTERNS),
                len(loaded_files),
            )

        log.info("Активных аккаунтов: %s", len(clients))
        await asyncio.gather(*(client.run_until_disconnected() for client in clients))
    finally:
        await asyncio.gather(*(client.disconnect() for client in clients), return_exceptions=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Остановка по Ctrl+C")
