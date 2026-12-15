"""Authentication: register, login, refresh (with rotation) and logout."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from wpw.api.deps import CurrentUser, get_db, optional_user, rate_limiter
from wpw.api.errors import ApiError, error_responses
from wpw.api.schemas import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse, UserOut
from wpw.api.security import (
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from wpw.core.config import Settings, get_settings
from wpw.core.db import aware, utcnow
from wpw.core.models import RefreshToken, User

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)

INVALID_CREDENTIALS = "Invalid e-mail or password"


def issue_tokens(db: Session, settings: Settings, user: User, family_id: str | None = None) -> TokenResponse:
    access, expires_in = create_access_token(settings, user.id, user.role)
    refresh, claims = create_refresh_token(settings, user.id, family_id)
    db.add(RefreshToken(jti=claims["jti"], user_id=user.id, family_id=claims["fam"],
                        expires_at=claims["exp"]))
    return TokenResponse(access_token=access, refresh_token=refresh, expires_in=expires_in,
                         role=user.role, user_id=user.id)


@router.post("/register", status_code=201, response_model=UserOut,
             responses=error_responses(400, 403, 409),
             summary="Create an account (role defaults to user; only an admin can create an admin)")
def register(body: RegisterRequest, request: Request, db: Session = Depends(get_db),
             caller: CurrentUser | None = Depends(optional_user), settings: Settings = Depends(get_settings)):
    rate_limiter.check(f"register:{request.client.host if request.client else '?'}",
                       settings.login_rate_limit_per_minute)
    if body.role == "admin" and (caller is None or not caller.is_admin):
        raise ApiError(403, "Only an administrator can create another administrator")
    email = body.email.lower()
    if db.scalar(select(User.id).where(func.lower(User.email) == email)) is not None:
        raise ApiError(409, "An account with this e-mail already exists")
    user = User(email=email, full_name=body.full_name.strip(), password_hash=hash_password(body.password),
                role=body.role)
    db.add(user)
    db.commit()
    logger.info("user registered", extra={"user_id": user.id, "role": user.role})
    return user


@router.post("/login", response_model=TokenResponse, responses=error_responses(400, 401, 429),
             summary="Verify credentials and return access + refresh tokens")
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db),
          settings: Settings = Depends(get_settings)):
    rate_limiter.check(f"login:{request.client.host if request.client else '?'}",
                       settings.login_rate_limit_per_minute)
    user = db.scalar(select(User).where(func.lower(User.email) == body.email.lower()))
    usable = user is not None and user.is_active and user.deleted_at is None
    # Always run bcrypt, so unknown e-mails and wrong passwords look identical.
    password_ok = verify_password(body.password, user.password_hash if usable else None)
    if not (usable and password_ok):
        logger.info("login failed")  # no e-mail in the log: it would leak which accounts exist
        raise ApiError(401, INVALID_CREDENTIALS, headers={"WWW-Authenticate": "Bearer"})
    user.last_login_at = utcnow()
    tokens = issue_tokens(db, settings, user)
    db.commit()
    request.state.user_id = user.id
    logger.info("login ok", extra={"user_id": user.id})
    return tokens


@router.post("/refresh", response_model=TokenResponse, responses=error_responses(400, 401),
             summary="Exchange a valid refresh token for new tokens (the old refresh token is rotated)")
def refresh(body: RefreshRequest, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    try:
        claims = decode_token(settings, body.refresh_token, "refresh")
    except TokenError as exc:
        raise ApiError(401, f"Invalid refresh token: {exc}") from exc
    stored = db.get(RefreshToken, claims["jti"])
    if stored is None:
        raise ApiError(401, "Invalid refresh token")
    if stored.revoked_at is not None:
        # A rotated token was used again: it may have been stolen. Revoke the family.
        db.execute(update(RefreshToken).where(RefreshToken.family_id == stored.family_id,
                                              RefreshToken.revoked_at.is_(None)).values(revoked_at=utcnow()))
        db.commit()
        logger.warning("refresh token reuse detected", extra={"user_id": stored.user_id})
        raise ApiError(401, "Refresh token already used; please log in again")
    if aware(stored.expires_at) < datetime.now(timezone.utc):
        raise ApiError(401, "Refresh token expired")
    user = db.get(User, stored.user_id)
    if user is None or not user.is_active or user.deleted_at is not None:
        raise ApiError(401, "Account disabled or deleted")
    stored.revoked_at = utcnow()
    tokens = issue_tokens(db, settings, user, family_id=stored.family_id)
    db.commit()
    return tokens


@router.post("/logout", status_code=204, responses=error_responses(400, 401),
             summary="Invalidate a refresh token")
def logout(body: RefreshRequest, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    try:
        claims = decode_token(settings, body.refresh_token, "refresh")
    except TokenError as exc:
        raise ApiError(401, f"Invalid refresh token: {exc}") from exc
    stored = db.get(RefreshToken, claims["jti"])
    if stored is None or stored.revoked_at is not None:
        raise ApiError(401, "Refresh token already invalid")
    stored.revoked_at = utcnow()
    db.commit()
    return Response(status_code=204)
