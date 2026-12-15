from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Zone(Base):
    __tablename__ = "zones"
    code: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    area_km2: Mapped[float] = mapped_column(Float)


class RiverPoint(Base):
    __tablename__ = "river_points"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    zone_code: Mapped[str] = mapped_column(ForeignKey("zones.code"))
    name: Mapped[str] = mapped_column(String(128))
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)


class WeatherDaily(Base):
    """Una fila per comarca, dia i tipus. La clau primària fa l'ETL idempotent."""
    __tablename__ = "weather_daily"
    zone_code: Mapped[str] = mapped_column(ForeignKey("zones.code"), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    kind: Mapped[str] = mapped_column(String(16), primary_key=True, default="forecast")
    solar_kwh_m2: Mapped[float | None] = mapped_column(Float)
    wind_cf: Mapped[float | None] = mapped_column(Float)
    precip_mm: Mapped[float | None] = mapped_column(Float)
    snowfall_cm: Mapped[float | None] = mapped_column(Float)


class RiverDischarge(Base):
    __tablename__ = "river_discharge"
    point_id: Mapped[int] = mapped_column(ForeignKey("river_points.id"), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    m3s: Mapped[float | None] = mapped_column(Float)


class InstalledCapacity(Base):
    """Capacitat instal·lada o prevista per comarca, tecnologia i estat."""
    __tablename__ = "installed_capacity"
    __table_args__ = (
        UniqueConstraint("source", "zone_code", "tech", "status", "ref_year", name="uq_capacity"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(32))
    zone_code: Mapped[str] = mapped_column(ForeignKey("zones.code"))
    tech: Mapped[str] = mapped_column(String(16))      # solar | wind | hydro
    status: Mapped[str] = mapped_column(String(16))    # in_service | planned
    ref_year: Mapped[int] = mapped_column(Integer, default=0)
    power_kw: Mapped[float | None] = mapped_column(Float)
    n_items: Mapped[int | None] = mapped_column(Integer)


class EtlRun(Base):
    __tablename__ = "etl_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(32))
    request_key: Mapped[str | None] = mapped_column(String(128), unique=True)
    started_at: Mapped[datetime] = mapped_column(DateTime)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(16), default="running")  # running|success|failed
    fetched: Mapped[int] = mapped_column(Integer, default=0)
    stored: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(String(2000))
