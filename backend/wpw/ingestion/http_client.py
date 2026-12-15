"""Resilient HTTP client used for every call to an external API (N1).

* explicit timeout on every request;
* retries with exponential backoff and jitter for transient failures
  (timeouts, connection errors, 5xx, 429), honouring ``Retry-After``;
* other 4xx errors are not retried;
* minimum interval between calls, to respect the source's rate limit;
* a circuit breaker per source: after N consecutive failed calls the source is
  not called for a cool-down period, then a single trial call decides whether
  it closes again.
"""

from __future__ import annotations

import logging
import random
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import httpx

logger = logging.getLogger(__name__)

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class SourceError(Exception):
    """A call to an external source failed for good."""

    def __init__(self, message: str, *, status: int | None = None, retryable: bool = False):
        super().__init__(message)
        self.status = status
        self.retryable = retryable


class CircuitOpenError(SourceError):
    """The circuit breaker refused the call without contacting the source."""


@dataclass
class CircuitBreaker:
    failure_threshold: int = 3
    cooldown_seconds: float = 300
    state: str = "closed"  # closed | open | half_open
    consecutive_failures: int = 0
    opened_at: float | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    clock: callable = time.monotonic

    def before_call(self) -> None:
        with self._lock:
            if self.state == "open":
                if self.clock() - (self.opened_at or 0) >= self.cooldown_seconds:
                    self.state = "half_open"  # let one trial call through
                else:
                    raise CircuitOpenError("circuit open: source temporarily disabled after repeated failures")

    def record_success(self) -> None:
        with self._lock:
            self.state, self.consecutive_failures, self.opened_at = "closed", 0, None

    def record_failure(self) -> None:
        with self._lock:
            self.consecutive_failures += 1
            if self.state == "half_open" or self.consecutive_failures >= self.failure_threshold:
                self.state, self.opened_at = "open", self.clock()

    def open_until(self) -> str:
        if self.state != "open" or self.opened_at is None:
            return ""
        remaining = self.cooldown_seconds - (self.clock() - self.opened_at)
        return (datetime.now(timezone.utc) + timedelta(seconds=max(remaining, 0))).isoformat()


class ResilientClient:
    def __init__(
        self,
        source: str,
        *,
        timeout: float = 20.0,
        max_attempts: int = 4,
        backoff_base: float = 1.0,
        backoff_max: float = 20.0,
        min_interval: float = 1.0,
        breaker: CircuitBreaker | None = None,
        transport: httpx.BaseTransport | None = None,
        sleep=time.sleep,
        headers: dict | None = None,
    ):
        self.source = source
        self.max_attempts = max_attempts
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max
        self.min_interval = min_interval
        self.breaker = breaker or CircuitBreaker()
        self._sleep = sleep
        self._last_call = 0.0
        self.last_headers: dict = {}
        self._rate_lock = threading.Lock()
        self._client = httpx.Client(
            timeout=httpx.Timeout(timeout, connect=min(timeout, 10.0)),
            transport=transport,
            headers={"User-Agent": "WattPerWeather/1.0 (academic project)", **(headers or {})},
        )

    def _respect_rate_limit(self) -> None:
        with self._rate_lock:
            wait = self.min_interval - (time.monotonic() - self._last_call)
            if wait > 0:
                self._sleep(wait)
            self._last_call = time.monotonic()

    def _backoff(self, attempt: int, retry_after: str | None) -> float:
        if retry_after and retry_after.isdigit():
            return min(float(retry_after), self.backoff_max)
        delay = min(self.backoff_base * 2 ** (attempt - 1), self.backoff_max)
        return delay * (0.5 + random.random() / 2)  # jitter avoids synchronised retries

    def get_json(self, url: str, params: dict | None = None):
        """GET ``url`` and decode JSON, applying the whole resilience policy."""
        self.breaker.before_call()
        last_error: SourceError | None = None
        for attempt in range(1, self.max_attempts + 1):
            self._respect_rate_limit()
            started = time.perf_counter()
            retry_after = None
            try:
                response = self._client.get(url, params=params)
                elapsed = round((time.perf_counter() - started) * 1000)
                self.last_headers = response.headers
                if response.status_code < 400:
                    logger.info(
                        "external call ok",
                        extra={"source": self.source, "url": url, "status": response.status_code,
                               "attempt": attempt, "elapsed_ms": elapsed},
                    )
                    self.breaker.record_success()
                    return response.json()
                retryable = response.status_code in RETRYABLE_STATUS
                retry_after = response.headers.get("Retry-After")
                last_error = SourceError(
                    f"{self.source} answered HTTP {response.status_code}: {response.text[:200]}",
                    status=response.status_code,
                    retryable=retryable,
                )
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                retryable = True
                last_error = SourceError(f"{self.source} unreachable: {type(exc).__name__}: {exc}", retryable=True)
            except ValueError as exc:  # invalid JSON body
                retryable = False
                last_error = SourceError(f"{self.source} returned invalid JSON: {exc}")

            logger.warning(
                "external call failed",
                extra={"source": self.source, "url": url, "attempt": attempt,
                       "retryable": retryable, "error": str(last_error)},
            )
            if not retryable:
                # A client error is our fault (bad request), not the source's health.
                raise last_error
            if attempt < self.max_attempts:
                self._sleep(self._backoff(attempt, retry_after))

        self.breaker.record_failure()
        assert last_error is not None
        raise last_error

    def close(self) -> None:
        self._client.close()
