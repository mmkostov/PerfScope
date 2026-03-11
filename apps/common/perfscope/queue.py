from __future__ import annotations

from redis import Redis
from rq import Queue

from .settings import Settings, get_settings


def get_redis_connection(settings: Settings | None = None) -> Redis:
    config = settings or get_settings()
    return Redis.from_url(config.redis_url)


def get_queue(settings: Settings | None = None) -> Queue:
    config = settings or get_settings()
    return Queue(name=config.queue_name, connection=get_redis_connection(config), default_timeout=180)


def get_queue_depth(settings: Settings | None = None) -> int:
    return get_queue(settings).count
