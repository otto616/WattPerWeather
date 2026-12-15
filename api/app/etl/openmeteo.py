"""ETL d'Open-Meteo: clima per comarca i cabals de riu."""
import logging
import time
from collections.abc import Callable
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.clients.http import ExternalSourceError, get_json
from app.db.models import RiverDischarge, RiverPoint, WeatherDaily, Zone
from app.etl.result import EtlResult
from app.etl.upsert import upsert

log = logging.getLogger("wpw.etl.openmeteo")

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
FLOOD_URL = "https://flood-api.open-meteo.com/v1/flood"
MJ_PER_KWH = 3.6
CUT_IN, RATED, CUT_OUT = 3.0, 12.0, 25.0


def wind_capacity_factor(v_ms: float | None) -> float | None:
    """Corba de potència simplificada: 0 sota 3 m/s, cub fins a 12, 1 fins a 25, 0 per sobre."""
    if v_ms is None:
        return None
    if v_ms < CUT_IN or v_ms > CUT_OUT:
        return 0.0
    if v_ms >= RATED:
        return 1.0
    return (v_ms**3 - CUT_IN**3) / (RATED**3 - CUT_IN**3)


def _as_list(payload: Any, expected: int, what: str) -> list[dict]:
    items = payload if isinstance(payload, list) else [payload]
    if len(items) != expected:
        raise ExternalSourceError(f"{what}: expected {expected} locations, got {len(items)}")
    return items


def _coords(points: list) -> dict[str, str]:
    return {
        "latitude": ",".join(str(p.lat) for p in points),
        "longitude": ",".join(str(p.lon) for p in points),
    }


def _mean(values: list[float | None]) -> float | None:
    valid = [v for v in values if v is not None]
    return sum(valid) / len(valid) if valid else None


def _weather_rows(zone_code: str, item: dict) -> list[dict]:
    daily = item.get("daily") or {}
    hourly = item.get("hourly") or {}
    wind_by_day: dict[str, list[float | None]] = {}
    for stamp, speed in zip(hourly.get("time", []), hourly.get("wind_speed_100m", [])):
        wind_by_day.setdefault(stamp[:10], []).append(wind_capacity_factor(speed))
    rows = []
    for i, day in enumerate(daily.get("time", [])):
        def pick(name: str):
            values = daily.get(name) or []
            return values[i] if i < len(values) else None

        radiation = pick("shortwave_radiation_sum")
        row = {
            "zone_code": zone_code,
            "day": day,
            "kind": "forecast",
            "solar_kwh_m2": None if radiation is None else radiation / MJ_PER_KWH,
            "wind_cf": _mean(wind_by_day.get(day, [])),
            "precip_mm": pick("precipitation_sum"),
            "snowfall_cm": pick("snowfall_sum"),
        }
        if any(row[k] is not None for k in ("solar_kwh_m2", "wind_cf", "precip_mm", "snowfall_cm")):
            rows.append(row)
    return rows


def _to_date(rows: list[dict]) -> list[dict]:
    from datetime import date
    return [{**r, "day": date.fromisoformat(r["day"])} for r in rows]


def _load_weather(session: Session, client: httpx.Client, sleep: Callable) -> EtlResult:
    zones = session.query(Zone).order_by(Zone.code).all()
    params = {
        **_coords(zones),
        "hourly": "wind_speed_100m",
        "daily": "shortwave_radiation_sum,precipitation_sum,snowfall_sum",
        "wind_speed_unit": "ms",
        "timezone": "Europe/Madrid",
        "past_days": 7,
        "forecast_days": 7,
    }
    items = _as_list(get_json(client, FORECAST_URL, params, sleep=sleep), len(zones), "forecast")
    rows = []
    for zone, item in zip(zones, items):
        rows += _weather_rows(zone.code, item)
    stored = upsert(session, WeatherDaily, _to_date(rows), ["zone_code", "day", "kind"])
    return EtlResult(fetched=len(rows), stored=stored)


def _load_discharge(session: Session, client: httpx.Client, sleep: Callable) -> EtlResult:
    points = session.query(RiverPoint).order_by(RiverPoint.id).all()
    params = {**_coords(points), "daily": "river_discharge", "past_days": 92, "forecast_days": 7}
    items = _as_list(get_json(client, FLOOD_URL, params, sleep=sleep), len(points), "flood")
    rows = []
    for point, item in zip(points, items):
        daily = item.get("daily") or {}
        for day, value in zip(daily.get("time", []), daily.get("river_discharge", [])):
            if value is not None:
                rows.append({"point_id": point.id, "day": day, "m3s": value})
    stored = upsert(session, RiverDischarge, _to_date(rows), ["point_id", "day"])
    return EtlResult(fetched=len(rows), stored=stored)


def run_openmeteo(session: Session, client: httpx.Client, *, sleep: Callable = time.sleep) -> EtlResult:
    """Carrega clima (obligatori) i cabals (si falla, es registra i es continua)."""
    result = _load_weather(session, client, sleep)  # si cau, llança ExternalSourceError
    session.commit()
    try:
        result.merge(_load_discharge(session, client, sleep))
        session.commit()
    except ExternalSourceError as exc:
        session.rollback()
        log.warning("flood discharge not loaded: %s", exc)
        result.errors.append(f"flood: {exc}")
    return result
