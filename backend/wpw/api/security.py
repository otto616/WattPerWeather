"""Password hashing (bcrypt, salted) and JWT access / refresh tokens."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from wpw.core.config import Settings

BCRYPT_ROUNDS = int(os.getenv("BCRYPT_ROUNDS", "12"))  # lowered only in tests

# Verified when the e-mail does not exist, so that a wrong e-mail and a wrong
# password take the same time and give the same answer (no user enumeration).
_DUMMY_HASH = bcrypt.hashpw(b"timing-equaliser", bcrypt.gensalt(rounds=BCRYPT_ROUNDS))


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode("ascii")


def verify_password(password: str, password_hash: str | None) -> bool:
    if password_hash is None:
        bcrypt.checkpw(password.encode("utf-8"), _DUMMY_HASH)
        return False
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))


class TokenError(Exception):
    pass


def create_access_token(settings: Settings, user_id: int, role: str) -> tuple[str, int]:
    expires_in = settings.access_token_minutes * 60
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "role": role, "type": "access", "jti": str(uuid.uuid4()),
               "iat": now, "exp": now + timedelta(seconds=expires_in)}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm), expires_in


def create_refresh_token(settings: Settings, user_id: int, family_id: str | None = None) -> tuple[str, dict]:
    now = datetime.now(timezone.utc)
    claims = {"sub": str(user_id), "type": "refresh", "jti": str(uuid.uuid4()),
              "fam": family_id or str(uuid.uuid4()), "iat": now,
              "exp": now + timedelta(days=settings.refresh_token_days)}
    return jwt.encode(claims, settings.jwt_secret, algorithm=settings.jwt_algorithm), claims


def decode_token(settings: Settings, token: str, expected_type: str) -> dict:
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm],
                            options={"require": ["exp", "sub", "type", "jti"]})
    except jwt.ExpiredSignatureError as exc:
        raise TokenError("token expired") from exc
    except jwt.PyJWTError as exc:
        raise TokenError("invalid token") from exc
    if claims.get("type") != expected_type:
        raise TokenError("wrong token type")
    return claims
