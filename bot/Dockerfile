FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
COPY backend ./backend
COPY bot ./bot
COPY shared ./shared

RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir .

CMD ["python", "-m", "bot.app.main"]
