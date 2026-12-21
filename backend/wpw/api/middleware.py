"""Request middleware: request id, structured access log and usage statistics.

Usage rows are buffered in memory and written in batches by a background
thread, so recording statistics never adds a database write to a request.
"""

from __future__ import annotations

import logging
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Request
from sqlalchemy import delete, insert

from wpw.core.config import get_settings
from wpw.core.db import session_scope, utcnow
from wpw.core.logging import request_id_var
from wpw.core.models import RefreshToken, RequestLog

logger = logging.getLogger("wpw.api.access")


class UsageRecorder:
    def __init__(self, flush_seconds: float = 2.0, max_buffer: int = 50_000):
        self._buffer: list[dict] = []
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._flush_seconds = flush_seconds
        self._max_buffer = max_buffer
        self._thread: threading.Thread | None = None

    def record(self, row: dict) -> None:
        with self._lock:
            if len(self._buffer) < self._max_buffer:  # drop rather than grow without bound
                self._buffer.append(row)

    def flush(self) -> int:
        with self._lock:
            rows, self._buffer = self._buffer, []
        if not rows:
            return 0
        try:
            with session_scope() as session:
                session.execute(insert(RequestLog), rows)
        except Exception:
            logger.warning("usage flush failed; rows discarded", extra={"rows": len(rows)})
            return 0
        return len(rows)

    def start(self) -> None:
        def loop():
            next_purge = time.monotonic()
            while not self._stop.wait(self._flush_seconds):
                self.flush()
                if time.monotonic() >= next_purge:  # keep the usage table bounded
                    next_purge = time.monotonic() + PURGE_EVERY_SECONDS
                    try:
                        purge_request_log(get_settings().request_log_retention_days)
                        purge_expired_refresh_tokens()
                    except Exception:
                        logger.warning("housekeeping purge failed", exc_info=True)

        self._thread = threading.Thread(target=loop, name="usage-flusher", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self.flush()


def purge_request_log(retention_days: int) -> int:
    """Delete usage rows older than the retention window; returns how many were removed."""
    cutoff = utcnow() - timedelta(days=retention_days)
    with session_scope() as session:
        return session.execute(delete(RequestLog).where(RequestLog.ts < cutoff)).rowcount or 0


def purge_expired_refresh_tokens(grace: timedelta = timedelta(days=1)) -> int:
    """Delete refresh tokens that expired more than ``grace`` ago; returns how many were removed.

    Safe for reuse detection: an expired refresh token is already refused by its own ``exp``
    claim before the database is looked up, so its row is no longer needed."""
    cutoff = utcnow() - grace
    with session_scope() as session:
        return session.execute(delete(RefreshToken).where(RefreshToken.expires_at < cutoff)).rowcount or 0


PURGE_EVERY_SECONDS = 6 * 3600
usage_recorder = UsageRecorder()


def install_request_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_context(request: Request, call_next):
        incoming = request.headers.get("X-Request-ID", "")
        request_id = incoming if 8 <= len(incoming) <= 64 and incoming.replace("-", "").isalnum() else str(uuid.uuid4())
        token = request_id_var.set(request_id)
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            duration = round((time.perf_counter() - start) * 1000, 2)
            route = request.scope.get("route")
            path = getattr(route, "path", None) or "unmatched"
            user_id = getattr(request.state, "user_id", None)
            # Query strings are not logged: they may carry tokens in some clients.
            logger.info("request", extra={"method": request.method, "path": path, "status": status,
                                          "duration_ms": duration, "user_id": user_id,
                                          "client": request.client.host if request.client else None})
            if path not in ("/health", "unmatched") and request.method != "OPTIONS":
                usage_recorder.record({"ts": datetime.now(timezone.utc), "method": request.method, "path": path,
                                       "status": status, "duration_ms": duration, "user_id": user_id,
                                       "request_id": request_id})
            request_id_var.reset(token)
