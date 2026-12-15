"""Memòria cau de resultats d'anàlisi.

Els resultats només canvien quan s'executa un ETL, així que es guarden en memòria
i es buiden quan un ETL acaba bé. El TTL és una xarxa de seguretat.
"""
import threading
import time
from collections.abc import Callable, Hashable
from typing import TypeVar

T = TypeVar("T")


class ResultCache:
    def __init__(self, ttl_seconds: float = 600.0, max_entries: int = 2000,
                 clock: Callable[[], float] = time.monotonic):
        self.ttl, self.max_entries, self._clock = ttl_seconds, max_entries, clock
        self._data: dict[Hashable, tuple[float, object]] = {}
        self._lock = threading.Lock()

    def get_or_compute(self, key: Hashable, compute: Callable[[], T]) -> T:
        now = self._clock()
        with self._lock:
            hit = self._data.get(key)
            if hit and now - hit[0] < self.ttl:
                return hit[1]  # type: ignore[return-value]
        value = compute()  # fora del bloqueig; si falla, no es guarda res
        with self._lock:
            if len(self._data) >= self.max_entries:
                self._data.clear()
            self._data[key] = (now, value)
        return value

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    def __len__(self) -> int:
        return len(self._data)


cache = ResultCache()
