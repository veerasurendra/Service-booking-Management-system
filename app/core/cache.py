import json
from typing import Any

from app.core.config import settings

try:
    import redis
except ImportError:
    redis = None


class Cache:
    def __init__(self):
        self.client = (
            redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
            if redis and settings.REDIS_URL
            else None
        )

    def get(self, key: str):
        if not self.client:
            return None
        value = self.client.get(key)
        if not value:
            return None
        # redis-py may return bytes or str; ensure we pass a str/bytes/bytearray to json.loads
        if isinstance(value, (bytes, bytearray)):
            try:
                value = value.decode()
            except Exception:
                return None
        if not isinstance(value, (str, bytes, bytearray)):
            return None
        return json.loads(value)

    def set(self, key: str, value, ttl: int | None = None):
        if self.client:
            self.client.setex(
                key, ttl or settings.CACHE_TTL_SECONDS, json.dumps(value, default=str)
            )

    def delete_prefix(self, prefix: str):
        if not self.client:
            return
        for key in self.client.scan_iter(f"{prefix}*"):
            self.client.delete(key)


cache = Cache()
