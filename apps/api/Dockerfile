FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY apps/common /app/apps/common
COPY apps/api /app/apps/api

RUN pip install --no-cache-dir -e /app/apps/common \
    && pip install --no-cache-dir -r /app/apps/api/requirements.txt

WORKDIR /app/apps/api
ENV PYTHONPATH=/app/apps/common:/app/apps/api

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
