FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
COPY backend ./backend
COPY bot ./bot
COPY shared ./shared

RUN mkdir -p /app/data && pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir .

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
