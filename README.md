<p align="center">
  <img src="assets/prev.png" alt="MindTrack banner" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/aiogram-Telegram%20Bot-2AABEE?style=flat-square&logo=telegram&logoColor=white" alt="aiogram" />
  <img src="https://img.shields.io/badge/SQLite-Database-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite" />
  <img src="https://img.shields.io/badge/Groq-LLM-F55036?style=flat-square&logoColor=white" alt="Groq" />
  <img src="https://img.shields.io/badge/Deepgram-STT-111827?style=flat-square&logoColor=white" alt="Deepgram" />
  <img src="https://img.shields.io/badge/Railway-Deploy-0B0D0E?style=flat-square&logo=railway&logoColor=white" alt="Railway" />
</p>

# MindTrack

MindTrack — Telegram-бот для трекинга самочувствия и привычек. Он помогает проходить check-in, отмечать привычки, смотреть недельную сводку с графиками и общаться с AI-ассистентом.

## Демо:

![Railway deployment](assets/railway-overview.png)
![Bot start](assets/bot-start.png)
![Weekly state chart demo](assets/weekly-demo-state.png)
![Weekly habits chart demo](assets/weekly-demo-habits.png)

## Что умеет бот:

- 🌤 Ежедневный check-in: настроение, энергия и заметка текстом или голосом
- ✅ Отметка привычек за сегодня
- 📊 Короткая сводка за неделю и два графика: состояние и прогресс привычек
- ⏰ Напоминание о check-in и авто-итоги недели
- ✍️ Добавление, редактирование и удаление привычек
- 👤 Профиль пользователя для более точных ответов
- 💬 Обычный чат и голосовые сообщения по теме самочувствия и привычек

## Основные команды:

- `/start` — открыть главное меню
- `/checkin` — пройти check-in за сегодня
- `/habits` — отметить привычки за сегодня
- `/summary` — показать итоги недели
- `/reminders` — открыть настройки напоминаний
- `/setup` — открыть управление привычками
- `/profile` — посмотреть или обновить профиль
- `/forget` — очистить короткую память AI-диалога
- `/cancel` — выйти из активного сценария

## Архитектура:

```text
  user Telegram
        │
        ▼
  Бот на aiogram
        │
        ▼
 Backend на FastAPI
  ├─ SQLite    -> пользователи, профиль, привычки, check-in, память
  ├─ Groq      -> AI-ответы, извлечение профиля, weekly summary
  └─ Deepgram  -> расшифровка голосовых
```

## Память:

В проекте используются три слоя состояния:

- `FSM-состояние` — активный шаг сценария, например внутри check-in
- `Короткая память AI-диалога` — последние сообщения обычного чата
- `Профиль пользователя` — имя, возраст, пол, город и другие сохраненные данные

Команды:

- `/profile` — показывает и обновляет профиль
- `/forget` — очищает только короткую память AI-диалога

## Структура проекта:

```text
bot_MAD/
├─ backend/              FastAPI API, модели, схемы, бизнес-логика
│  └─ app/
│     ├─ api/            HTTP routes и общие зависимости
│     ├─ models/         SQLAlchemy-модели
│     ├─ schemas/        Pydantic-схемы
│     └─ services/       AI, summary, charts, dedup, transcription
├─ bot/                  Telegram-бот на aiogram
│  └─ app/
│     ├─ handlers/       команды и пользовательские сценарии
│     ├─ keyboards/      reply и inline клавиатуры
│     ├─ services/       backend client, reminder loop, presenter logic
│     └─ states/         FSM-состояния сценариев
├─ shared/               общие константы и вспомогательные данные
├─ assets/               скриншоты и demo-графики для README.md
├─ docker-compose.yml    локальный запуск через Docker
├─ pyproject.toml        зависимости и packaging
└─ README.md             описание проекта
```

## Переменные окружения:

```env
BOT_TOKEN=
BACKEND_API_SECRET=

BACKEND_BASE_URL=http://backend:8000
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
APP_ENV=production
DATABASE_URL=sqlite+aiosqlite:///./data/mindtrack.db

GROQ_API_KEY=
GROQ_BASE_URL=https://api.groq.com/openai/v1
GROQ_MODEL=openai/gpt-oss-120b
GROQ_TIMEOUT=20

DEEPGRAM_API_KEY=
DEEPGRAM_BASE_URL=https://api.deepgram.com/v1
DEEPGRAM_MODEL=nova-3
DEEPGRAM_LANGUAGE=multi
DEEPGRAM_TIMEOUT=20

POLLING_TIMEOUT=30
BACKEND_REQUEST_TIMEOUT=15
ASSISTANT_REQUEST_TIMEOUT=35
TRANSCRIPTION_REQUEST_TIMEOUT=35
REMINDER_POLL_INTERVAL=60
```

## Локальный запуск:

### Через Docker Compose

1. Заполни `.env`
2. Подними сервисы:

```bash
docker compose up -d --build
```

3. Проверь backend:

```text
http://127.0.0.1:8000/api/v1/health
```

### Без Docker

Если нужен прямой локальный запуск, сначала верни в `.env`:

```env
BACKEND_BASE_URL=http://localhost:8000
APP_ENV=development
```

Потом запусти отдельно:

```bash
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
python -m bot.app.main
```

## Деплой:

Текущий деплой:

- `backend` и `bot` как отдельный сервис
- persistent volume для `SQLite`
- `Groq` и `Deepgram` как внешние API

Особенности:

- `bot` работает через `polling` и ходит в `backend` по внутренней сети Railway
- backend дополнительно защищен server-side secret
- webhook для Telegram не используется

## Ограничения:

- Бот не является медицинским инструментом
- Нет персональных напоминаний по отдельным привычкам и времени
- Weekly summary использует календарную неделю
