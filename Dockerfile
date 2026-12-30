FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home app

COPY alembic.ini .
COPY backend ./backend
COPY extension/study.html extension/study.css extension/study.js ./extension/

USER app
