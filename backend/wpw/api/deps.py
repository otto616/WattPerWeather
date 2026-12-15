"""FastAPI dependencies: database session, current user, roles, rate limiting."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from collections.abc import Iterator
from dataclasses import dataclass

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from wpw.api.errors import ApiError
from wpw.api.security import TokenError, decode_token
from wpw.core.config import Settings, get_settings
from wpw.core.db import session_factory
from wpw.core.models import User

bearer = HTTPBearer(auto_error=False, description="Access token from POST /auth/login")


def get_db() -> Iterator[Session]:
    session = session_factory()()
    try:
        yield session
    finally:
        session.close()


class RateLimiter:
    """Sliding-window limiter kept in memory (one API process)."""

    def __init__(self):
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window: float = 60.0) -> None:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > window:
                hits.popleft()
            if len(hits) >= limit:
                retry = int(window - (now - hits[0])) + 1
                raise ApiError(429, f"Too many requests; retry in {retry} s", headers={"Retry-After": str(retry)})
            hits.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = RateLimiter()


@dataclass
class CurrentUser:
    id: int
    role: str
    email: str

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


def _user_from_token(request: Request, credentials, db: Session, settings: Settings) -> CurrentUser | None:
    if credentials is None:
        return None
    try:
        claims = decode_token(settings, credentials.credentials, "access")
    except TokenError as exc:
        raise ApiError(401, f"Invalid access token: {exc}", headers={"WWW-Authenticate": "Bearer"}) from exc
    user = db.get(User, int(claims["sub"]))
    if user is None or not user.is_active or user.deleted_at is not None:
        raise ApiError(401, "Account disabled or deleted", headers={"WWW-Authenticate": "Bearer"})
    current = CurrentUser(user.id, user.role, user.email)
    request.state.user_id = user.id  # for the usage statistics
    rate_limiter.check(f"user:{user.id}", settings.user_rate_limit_per_minute)
    return current


def optional_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CurrentUser | None:
    return _user_from_token(request, credentials, db, settings)


def current_user(user: CurrentUser | None = Depends(optional_user)) -> CurrentUser:
    if user is None:
        raise ApiError(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    return user


def require_admin(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    if not user.is_admin:
        raise ApiError(403, "Administrator role required")
    return user
