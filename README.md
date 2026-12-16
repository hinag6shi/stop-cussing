# Stop Cussing — Telegram user-bot

Небольшой user-bot на Telethon: слушает **ваши исходящие текстовые сообщения** и редактирует сообщение, заменяя слова из `profanity.txt` на `МЯУ`.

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

Отредактируйте `profanity.txt`: одно слово/форма на строку, строки с `#` игнорируются. Совпадение регистронезависимое и ищется по целому слову. Разные окончания нужно перечислить отдельно. После изменения словаря перезапустите процесс/контейнер.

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
- Список слов небольшой и примерный; добавьте нужные формы в свой `profanity.txt`.
