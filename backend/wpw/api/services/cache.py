"""In-process cache for analytical results (load-test improvement, N2).

Analytical answers only change when an ETL finishes, so entries are keyed by
the request parameters *and* a data version (the time of the last finished
ETL run). A new run therefore invalidates everything at once, and a TTL
bounds the life of any entry. The version itself is looked up at most once
every few seconds.
"""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from wpw.core.models import EtlRun


class AnalyticsCache:
    def __init__(self, ttl_seconds: float = 300, max_entries: int = 512, version_check_seconds: float = 5):
        self.ttl = ttl_seconds
        self.max_entries = max_entries
        self.version_check = version_check_seconds
        self.enabled = True
        self._entries: OrderedDict[tuple, tuple[float, Any]] = OrderedDict()
        self._lock = threading.Lock()
        self._version: str | None = None
        self._version_checked = 0.0
        self.hits = 0
        self.misses = 0

    def data_version(self, session: Session) -> str:
        now = time.monotonic()
        if self._version is None or now - self._version_checked > self.version_check:
            latest = session.scalar(select(func.max(EtlRun.finished_at)))
            self._version = str(latest)
            self._version_checked = now
        return self._version

    def get_or_compute(self, session: Session, key: tuple, compute: Callable[[], Any]) -> Any:
        if not self.enabled:
            return compute()
        full_key = (self.data_version(session), *key)
        now = time.monotonic()
        with self._lock:
            entry = self._entries.get(full_key)
            if entry and now - entry[0] < self.ttl:
                self._entries.move_to_end(full_key)
                self.hits += 1
                return entry[1]
        value = compute()
        with self._lock:
            self.misses += 1
            self._entries[full_key] = (now, value)
            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)
        return value

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._version = None

    def stats(self) -> dict:
        return {"enabled": self.enabled, "entries": len(self._entries), "hits": self.hits, "misses": self.misses,
                "ttl_seconds": self.ttl}


analytics_cache = AnalyticsCache()
