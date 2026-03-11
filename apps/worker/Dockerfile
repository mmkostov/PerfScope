FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY apps/common /app/apps/common
COPY apps/worker /app/apps/worker

RUN pip install --no-cache-dir -e /app/apps/common \
    && pip install --no-cache-dir -r /app/apps/worker/requirements.txt

WORKDIR /app/apps/worker
ENV PYTHONPATH=/app/apps/common:/app/apps/worker

EXPOSE 9101

CMD ["python", "main.py"]
