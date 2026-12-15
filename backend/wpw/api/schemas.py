"""Request and response models (validation + OpenAPI documentation)."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Role = Literal["user", "admin"]


def _check_password(value: str) -> str:
    if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
        raise ValueError("password must contain at least one letter and one digit")
    return value


class RegisterRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {
        "email": "anna@example.com", "password": "Sunny2026!", "full_name": "Anna Puig"}})

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=120)
    role: Role = "user"

    _password = field_validator("password")(_check_password)


class LoginRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"email": "anna@example.com", "password": "Sunny2026!"}})

    # Not validated as an e-mail: a malformed address must get the same 401 as a wrong one.
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=10, max_length=2000)


class TokenResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {
        "access_token": "eyJhbGciOiJIUzI1NiIs...", "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
        "token_type": "bearer", "expires_in": 900, "role": "user", "user_id": 7}})

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    role: Role
    user_id: int


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, json_schema_extra={"example": {
        "id": 7, "email": "anna@example.com", "full_name": "Anna Puig", "role": "user", "is_active": True,
        "created_at": "2026-12-15T10:00:00Z", "updated_at": "2026-12-15T10:00:00Z",
        "last_login_at": "2026-12-15T10:05:00Z", "deleted_at": None}})

    id: int
    email: str
    full_name: str
    role: Role
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_login_at: datetime | None = None
    deleted_at: datetime | None = None


class UserUpdate(BaseModel):
    """Partial update: only the fields sent are changed."""

    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": {"full_name": "Anna Puig i Soler"}})

    email: EmailStr | None = None
    full_name: str | None = Field(default=None, max_length=120)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    current_password: str | None = Field(default=None, max_length=128)
    is_active: bool | None = Field(default=None, description="Admin only")

    @field_validator("password")
    @classmethod
    def password_rules(cls, value):
        return value if value is None else _check_password(value)


class RoleUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"role": "admin"}})

    role: Role


class Page(BaseModel):
    page: int
    limit: int
    total: int
    pages: int


class UserPage(Page):
    items: list[UserOut]


class FavoriteIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {
        "note": "Family land near Lleida", "alert_metric": "opportunity_solar",
        "alert_threshold": 0.6}})

    county_code: str | None = Field(default=None, pattern=r"^\d{2}$", description="Optional; must match the path")
    note: str = Field(default="", max_length=280)
    alert_metric: Literal["opportunity_solar", "opportunity_wind", "opportunity_hydro", "opportunity_all"] | None = None
    alert_threshold: float | None = Field(default=None, ge=0, le=1)


class EtlRunOut(BaseModel):
    run_id: str
    source: str
    status: str
    fetched: int
    stored: int
    errors: int | None = None
    error: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    trigger: str | None = None
    reused: bool | None = None
    details: dict | None = None
