"""Aggressive, simple disk cache for external data calls.

Every live data source in this app (NSE archives, Yahoo Finance) is rate-limited,
occasionally blocked, and slow at scale. Per spec: cache aggressively, rate-limit,
back off on errors. This is a minimal TTL cache -- no extra dependency, just JSON
files under backend/.cache/.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable, Optional

CACHE_DIR = Path(__file__).resolve().parent.parent.parent / ".cache"


def _key_to_path(key: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return CACHE_DIR / f"{digest}.json"


def cache_get(key: str, ttl_seconds: float) -> Optional[Any]:
    path = _key_to_path(key)
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return None
    age = time.time() - payload.get("cached_at", 0)
    if age > ttl_seconds:
        return None
    return payload.get("data")


def cache_set(key: str, data: Any) -> None:
    path = _key_to_path(key)
    payload = {"cached_at": time.time(), "data": data}
    path.write_text(json.dumps(payload))


def cached(key: str, ttl_seconds: float, fetch_fn: Callable[[], Any]) -> tuple[Any, bool]:
    """Returns (data, from_cache). Calls fetch_fn only on a cache miss/stale entry."""

    hit = cache_get(key, ttl_seconds)
    if hit is not None:
        return hit, True
    data = fetch_fn()
    cache_set(key, data)
    return data, False


def cache_age_seconds(key: str) -> Optional[float]:
    path = _key_to_path(key)
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return None
    return time.time() - payload.get("cached_at", 0)
