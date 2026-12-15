"""User management. Users see and change only their own profile; admins any."""

from __future__ import annotations

import logging
import math
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from wpw.api.deps import CurrentUser, current_user, get_db, require_admin
from wpw.api.errors import ApiError, error_responses
from wpw.api.examples import ok
from wpw.api.schemas import RoleUpdate, UserOut, UserPage, UserUpdate
from wpw.api.security import hash_password, verify_password
from wpw.core.db import utcnow
from wpw.core.models import RefreshToken, User

router = APIRouter(prefix="/users", tags=["users"])
logger = logging.getLogger(__name__)


def _load(db: Session, user_id: int, caller: CurrentUser, include_deleted: bool = False) -> User:
    if not caller.is_admin and caller.id != user_id:
        raise ApiError(403, "You can only access your own profile")
    user = db.get(User, user_id)
    if user is None or (user.deleted_at is not None and not include_deleted):
        raise ApiError(404, f"User {user_id} not found")
    return user


def _revoke_tokens(db: Session, user_id: int) -> None:
    db.execute(update(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
               .values(revoked_at=utcnow()))


@router.get("", response_model=UserPage, responses={**ok("users"), **error_responses(400, 401, 403)},
            summary="Paginated list of users, filter by role (admin only)")
def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    role: Literal["user", "admin"] | None = None,
    q: str | None = Query(None, max_length=100, description="Search in e-mail and name"),
    include_deleted: bool = False,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    query = select(User)
    if role:
        query = query.where(User.role == role)
    if not include_deleted:
        query = query.where(User.deleted_at.is_(None))
    if q:
        pattern = f"%{q.lower()}%"
        query = query.where(func.lower(User.email).like(pattern) | func.lower(User.full_name).like(pattern))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(User.id).offset((page - 1) * limit).limit(limit)).all()
    return {"items": items, "page": page, "limit": limit, "total": total, "pages": math.ceil(total / limit)}


@router.get("/{user_id}", response_model=UserOut, responses=error_responses(401, 403, 404),
            summary="Profile (own, or any for admins)")
def get_user(user_id: int, db: Session = Depends(get_db), caller: CurrentUser = Depends(current_user)):
    return _load(db, user_id, caller, include_deleted=caller.is_admin)


@router.put("/{user_id}", response_model=UserOut, responses=error_responses(400, 401, 403, 404, 409),
            summary="Partial profile update (own, or any for admins)")
def update_user(user_id: int, body: UserUpdate, db: Session = Depends(get_db),
                caller: CurrentUser = Depends(current_user)):
    user = _load(db, user_id, caller)
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise ApiError(400, "Nothing to update")
    if "is_active" in changes and not caller.is_admin:
        raise ApiError(403, "Only an administrator can activate or deactivate accounts")
    if "password" in changes and not caller.is_admin:
        if not body.current_password or not verify_password(body.current_password, user.password_hash):
            raise ApiError(400, "current_password is required and must be correct to change the password")
    if body.email and body.email.lower() != user.email:
        if db.scalar(select(User.id).where(func.lower(User.email) == body.email.lower())) is not None:
            raise ApiError(409, "An account with this e-mail already exists")
        user.email = body.email.lower()
    if body.full_name is not None:
        user.full_name = body.full_name.strip()
    if body.password:
        user.password_hash = hash_password(body.password)
        _revoke_tokens(db, user.id)
    if body.is_active is not None:
        user.is_active = body.is_active
        if not body.is_active:
            _revoke_tokens(db, user.id)
    user.updated_at = utcnow()
    db.commit()
    logger.info("user updated", extra={"user_id": user.id, "fields": sorted(changes)})
    return user


@router.delete("/{user_id}", status_code=204, responses=error_responses(401, 403, 404),
               summary="Soft delete (own account, or any for admins)")
def delete_user(user_id: int, db: Session = Depends(get_db), caller: CurrentUser = Depends(current_user)):
    user = _load(db, user_id, caller)
    user.deleted_at = utcnow()
    user.is_active = False
    _revoke_tokens(db, user.id)
    db.commit()
    logger.info("user soft-deleted", extra={"user_id": user.id, "by": caller.id})
    return Response(status_code=204)


@router.put("/{user_id}/role", response_model=UserOut, responses=error_responses(400, 401, 403, 404),
            summary="Change a user's role (admin only)")
def change_role(user_id: int, body: RoleUpdate, db: Session = Depends(get_db),
                caller: CurrentUser = Depends(require_admin)):
    user = _load(db, user_id, caller)
    if user.id == caller.id and body.role != "admin":
        admins = db.scalar(select(func.count()).where(User.role == "admin", User.deleted_at.is_(None)))
        if admins <= 1:
            raise ApiError(400, "The last administrator cannot remove its own admin role")
    user.role = body.role
    user.updated_at = utcnow()
    db.commit()
    logger.info("role changed", extra={"user_id": user.id, "role": body.role, "by": caller.id})
    return user
