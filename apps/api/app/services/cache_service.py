from __future__ import annotations

import json
import logging

import redis

from apps.api.app.core.config import settings


logger = logging.getLogger(__name__)

_redis_client: redis.Redis | None = None


def get_redis_client() -> redis.Redis | None:
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    try:
        _redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
        _redis_client.ping()
        return _redis_client
    except Exception as exc:
        logger.warning("Redis unavailable, continuing without cache: %s", exc)
        _redis_client = None
        return None


def get_json(key: str) -> dict | None:
    client = get_redis_client()
    if client is None:
        return None
    raw = client.get(key)
    return json.loads(raw) if raw else None


def set_json(key: str, payload: dict, ttl: int) -> None:
    client = get_redis_client()
    if client is None:
        return
    client.setex(key, ttl, json.dumps(payload))


def delete_key(key: str) -> None:
    client = get_redis_client()
    if client is None:
        return
    client.delete(key)

