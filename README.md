# Stop Cussing — Telegram user-bot

Небольшой user-bot на Telethon: слушает **ваши исходящие текстовые сообщения** и редактирует сообщение, заменяя слова из русскоязычного `profanity.txt` и англоязычного `profanity_en.txt` на `МЯУ`.

> Telegram сначала отправляет исходное сообщение и только потом бот может отредактировать его. Поэтому собеседник может успеть увидеть исходный текст или получить уведомление о редактировании. Это ограничение Telegram для такого способа работы.

## Требования

- Python 3.10+ (или Docker с Docker Compose)
- API ID и API Hash Telegram с [my.telegram.org](https://my.telegram.org)
- Аккаунт Telegram, от имени которого будет работать бот

## Быстрый запуск локально

```bash
git clone <URL-репозитория>
cd stop-cussing
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Заполните `TG_API_ID` и `TG_API_HASH` в `.env`, затем:

```bash
python main.py
```

При первом запуске Telethon попросит номер телефона, код из Telegram и, если включена, пароль двухэтапной проверки. После успешной авторизации создастся файл сессии. **Никому не передавайте `.env` и `*.session`: сессия дает доступ к аккаунту.** Они исключены из git.

Можно подключить несколько аккаунтов в одном процессе: задайте в `.env` `TG_SESSION_NAMES=stopcussing,stopcussing_2` (имена через запятую). Существующее имя сессии оставьте первым, чтобы использовать уже созданный вход; для каждого нового имени при запуске потребуется отдельная авторизация. Одинаковый `TG_API_ID` и `TG_API_HASH` применяются ко всем аккаунтам. В Docker файлы сессий хранятся в `./data`.

Остановить процесс: `Ctrl+C`.

## Установка как системная служба

Для сервера с Python установите проект и зависимости, создайте `.env`, выполните первый запуск вручную для авторизации, затем создайте unit `/etc/systemd/system/stop-cussing.service`:

```ini
[Unit]
Description=Telegram Stop Cussing user-bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=/opt/stop-cussing
ExecStart=/opt/stop-cussing/.venv/bin/python /opt/stop-cussing/main.py
Restart=always
RestartSec=5
User=telegrambot

[Install]
WantedBy=multi-user.target
```

Создайте отдельного пользователя `telegrambot` и передайте ему права на каталог проекта и файл сессии. Затем включите службу:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now stop-cussing
sudo journalctl -u stop-cussing -f
```

## Запуск через Docker Compose

На хосте должны быть Docker и Docker Compose. В корне проекта:

```bash
cp .env.example .env
# заполните TG_API_ID и TG_API_HASH
docker compose build
docker compose run --rm bot
```

Первый запуск запросит код авторизации. После успешного входа сессия останется в `./data`. Теперь запускайте в фоне:

```bash
docker compose up -d
docker compose logs -f bot
```

Перезапуск и остановка: `docker compose restart` и `docker compose down`.

## Словарь

Укажите в `.env` `PROFANITY_FILES=profanity.txt,profanity_ru_extended.txt,profanity_en.txt,my_words.txt`, чтобы загрузить сразу несколько словарей. Каждый файл содержит одно слово или фразу на строку; строки с `#` игнорируются. Совпадение регистронезависимое и ищется по целому слову или фразе. Большой русский список содержит 4 948 вариантов из [LDNOOBW V2](https://github.com/LDNOOBWV2/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words_V2); данные опубликованы под CC0, копия лицензии находится в `RU-PROFANITY-LIST-LICENSE.txt`. Английский список содержит распространенные варианты и формы. Словари не гарантируют обнаружение всех ругательств, сленга и новых обходов и могут давать ложные срабатывания; удаляйте ненужные строки.

Обновляйте базы командами `python scripts/update_profanity_ru.py` и `python scripts/update_profanity_en.py`. Собственные слова добавляйте в `profanity.txt`, чтобы обновление скачиваемой базы их не затронуло. Текст замены задается в `.env`, например `PROFANITY_REPLACEMENT=МЯУ` или `PROFANITY_REPLACEMENT=котик`. В Docker пользовательские списки держите рядом с остальными `profanity*.txt` файлами в корне проекта. После изменения `.env` или словарей перезапустите процесс; для Docker пересоберите контейнер командой `docker compose up -d --build`.

Английский файл взят из [dsojevic/profanity-list](https://github.com/dsojevic/profanity-list) (434 записи, 809 вариантов в проектном источнике); условия MIT сохранены в `PROFANITY-LIST-LICENSE.txt`. Обновление словарей выполняется вручную; исходящие сообщения не передаются стороннему API.

Сейчас замена полностью заменяет слово на `МЯУ`; пунктуация вокруг слова сохраняется. Обрабатываются текст и подписи к медиа, если Telegram позволяет редактировать конкретное сообщение. Команды и прочие исходящие сообщения проверяются наравне с обычным текстом.

## Git и обновление

Репозиторий не содержит секретов и файлов сессий. Для собственного удаленного репозитория создайте пустой проект у выбранного Git-хостинга и подключите его:

```bash
git remote add origin <URL-вашего-репозитория>
git push -u origin main
```

Чтобы обновить код на сервере: `git pull`, затем пересоберите контейнер (`docker compose up -d --build`) либо перезапустите systemd службу. Не коммитьте `.env`, `data/` или файлы `*.session`.

## Ограничения

- User-bot использует обычную пользовательскую учетную запись Telegram, не BotFather-токен.
- Сообщения могут быть отредактированы только там, где Telegram разрешает редактирование.
- Словари покрывают распространенные варианты, но не все формы и обходы; при необходимости добавьте свои строки в соответствующий файл.
