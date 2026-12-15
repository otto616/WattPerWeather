"""Relational data model (PostgreSQL).

Natural keys are declared as primary keys or unique constraints: the ETLs
upsert on them, which is what makes a repeated run idempotent.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from wpw.core.db import Base, utcnow


# --------------------------------------------------------------------------- users
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), default="")
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(20), default="user", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RefreshToken(Base):
    """One row per issued refresh token. ``family_id`` links rotated tokens so a
    reused (stolen) token revokes the whole family."""

    __tablename__ = "refresh_tokens"

    jti: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    family_id: Mapped[str] = mapped_column(String(36), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FavoriteCounty(Base):
    """Counties a user follows (the user's own resources)."""

    __tablename__ = "favorite_counties"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    county_code: Mapped[str] = mapped_column(ForeignKey("counties.code"), primary_key=True)
    note: Mapped[str] = mapped_column(String(280), default="")
    alert_metric: Mapped[str | None] = mapped_column(String(20), nullable=True)
    alert_threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# --------------------------------------------------------------------- reference
class County(Base):
    __tablename__ = "counties"

    code: Mapped[str] = mapped_column(String(2), primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    capital: Mapped[str] = mapped_column(String(80))
    area_km2: Mapped[float] = mapped_column(Float)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)


# ----------------------------------------------------------------- source 1: Open-Meteo
class WeatherDaily(Base):
    __tablename__ = "weather_daily"

    county_code: Mapped[str] = mapped_column(ForeignKey("counties.code"), primary_key=True)
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    radiation_mj_m2: Mapped[float | None] = mapped_column(Float, nullable=True)
    sunshine_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_mean_kmh: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_max_kmh: Mapped[float | None] = mapped_column(Float, nullable=True)
    precipitation_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    snowfall_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_forecast: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (Index("ix_weather_daily_date", "date"),)


class RiverDischargeDaily(Base):
    __tablename__ = "river_discharge_daily"

    county_code: Mapped[str] = mapped_column(ForeignKey("counties.code"), primary_key=True)
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    discharge_max_m3s: Mapped[float | None] = mapped_column(Float, nullable=True)
    discharge_mean_m3s: Mapped[float | None] = mapped_column(Float, nullable=True)
    points: Mapped[int] = mapped_column(Integer, default=0)
    is_forecast: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (Index("ix_river_discharge_daily_date", "date"),)


# ----------------------------------------------------------------- source 2: ICAEN
class EnergyProject(Base):
    """Individual wind farms and solar plants (one row per project and municipality)."""

    __tablename__ = "energy_projects"

    dataset: Mapped[str] = mapped_column(String(30), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(60), primary_key=True)
    municipality_code: Mapped[str] = mapped_column(String(6), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    technology: Mapped[str] = mapped_column(String(10), index=True)
    county_code: Mapped[str] = mapped_column(ForeignKey("counties.code"), index=True)
    municipality: Mapped[str] = mapped_column(String(120))
    capacity_mw: Mapped[float] = mapped_column(Float)  # share located in this municipality
    total_capacity_mw: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), index=True)
    status_raw: Mapped[str] = mapped_column(String(60))
    holder: Mapped[str] = mapped_column(String(200), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CapacityAggregate(Base):
    """Installed capacity aggregated per county, technology and year.

    ``self_consumption`` comes from the self-consumption register (year the
    installation started), ``production_register`` from the general register of
    production plants (yearly snapshot, last year 2023).
    """

    __tablename__ = "capacity_aggregates"

    dataset: Mapped[str] = mapped_column(String(30), primary_key=True)
    county_code: Mapped[str] = mapped_column(ForeignKey("counties.code"), primary_key=True)
    technology: Mapped[str] = mapped_column(String(10), primary_key=True)
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    capacity_mw: Mapped[float] = mapped_column(Float)
    installations: Mapped[int] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# --------------------------------------------------------------------- operations
class EtlRun(Base):
    __tablename__ = "etl_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source: Mapped[str] = mapped_column(String(20), index=True)
    request_key: Mapped[str] = mapped_column(String(100), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="queued")
    trigger: Mapped[str] = mapped_column(String(20), default="manual")
    requested_by: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fetched: Mapped[int] = mapped_column(Integer, default=0)
    stored: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict)


class RequestLog(Base):
    """One row per API request, written in batches (usage statistics)."""

    __tablename__ = "request_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    method: Mapped[str] = mapped_column(String(8))
    path: Mapped[str] = mapped_column(String(120), index=True)
    status: Mapped[int] = mapped_column(Integer)
    duration_ms: Mapped[float] = mapped_column(Float)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    request_id: Mapped[str] = mapped_column(String(36))
