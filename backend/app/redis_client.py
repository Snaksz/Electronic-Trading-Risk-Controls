"""Redis client used for duplicate-order detection and hot risk state.

Falls back to an in-process fake when Redis is unavailable (e.g. unit tests)
so the rules engine stays testable without external infrastructure.
"""
import time
from typing import Optional

import redis

from .config import get_settings

settings = get_settings()


class _FakeRedis:
    """Minimal in-memory stand-in supporting the ops the app uses."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[str, float]] = {}

    def set(self, key, value, nx=False, ex=None):
        now = time.time()
        existing = self._store.get(key)
        if existing and existing[1] > now:
            if nx:
                return None
        expiry = now + ex if ex else float("inf")
        self._store[key] = (str(value), expiry)
        return True

    def get(self, key):
        item = self._store.get(key)
        if not item or item[1] <= time.time():
            self._store.pop(key, None)
            return None
        return item[0]

    def ping(self):
        return True


def _build_client():
    try:
        client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
        client.ping()
        return client
    except Exception:  # noqa: BLE001 - degrade gracefully for local/test runs
        return _FakeRedis()


redis_client = _build_client()


def register_order_fingerprint(fingerprint: str, ttl_seconds: Optional[int] = None) -> bool:
    """Return True if this fingerprint is new within the dedupe window.

    Uses SET NX EX so the check-and-set is atomic across API workers.
    """
    ttl = ttl_seconds or settings.duplicate_window_seconds
    key = f"order:fp:{fingerprint}"
    was_set = redis_client.set(key, "1", nx=True, ex=ttl)
    return bool(was_set)
