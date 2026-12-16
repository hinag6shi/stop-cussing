"""Download the maintained English word list used by this project."""

from __future__ import annotations

from pathlib import Path
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DESTINATION = PROJECT_ROOT / "profanity_en.txt"
SOURCE_URL = "https://raw.githubusercontent.com/dsojevic/profanity-list/main/en.txt"


def main() -> None:
    request = Request(SOURCE_URL, headers={"User-Agent": "stop-cussing-wordlist-updater"})
    with urlopen(request, timeout=20) as response:
        content = response.read().decode("utf-8")

    entries = [line.strip() for line in content.splitlines() if line.strip()]
    if len(entries) < 100:
        raise RuntimeError(f"Список подозрительно короткий: {len(entries)} строк")

    DESTINATION.write_text("\n".join(entries) + "\n", encoding="utf-8")
    print(f"Обновлен {DESTINATION.name}: {len(entries)} вариантов")


if __name__ == "__main__":
    main()
