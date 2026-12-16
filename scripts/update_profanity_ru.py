"""Download the Russian profanity list used by this project."""

from __future__ import annotations

from pathlib import Path
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DESTINATION = PROJECT_ROOT / "profanity_ru_extended.txt"
SOURCE_URL = (
    "https://raw.githubusercontent.com/LDNOOBWV2/"
    "List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words_V2/main/data/ru.txt"
)


def main() -> None:
    request = Request(SOURCE_URL, headers={"User-Agent": "stop-cussing-wordlist-updater"})
    with urlopen(request, timeout=30) as response:
        content = response.read().decode("utf-8")

    entries = [line.strip() for line in content.splitlines() if line.strip()]
    if len(entries) < 1000:
        raise RuntimeError(f"Список подозрительно короткий: {len(entries)} строк")

    temporary_file = DESTINATION.with_suffix(".txt.tmp")
    temporary_file.write_text("\n".join(entries) + "\n", encoding="utf-8")
    temporary_file.replace(DESTINATION)
    print(f"Обновлен {DESTINATION.name}: {len(entries)} вариантов")


if __name__ == "__main__":
    main()
