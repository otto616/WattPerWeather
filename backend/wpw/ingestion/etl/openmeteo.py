"""ETL for Open-Meteo (source 1): daily weather and river discharge per county.

Endpoints used (free, no key, non-commercial use, CC BY 4.0):

* Historical Weather API (archive-api) for the past, ERA5-based.
* Forecast API for the last few days and the next week (archive lags behind).
* Flood API (GloFAS) for daily river discharge, past and forecast.

Rate limit: 600 weighted calls per minute, 5,000 per hour, 10,000 per day. A
request for many locations or a long period costs more than one call; the
cost is returned in the ``X-RateLimit-Cost`` header, and the ETL pauses after
each request so the run stays under the per-minute budget.

The run is incremental: it starts a few days before the last stored date
(overlap is harmless because rows are upserted on county + date).
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from datetime import date, timedelta
from statistics import mean

from sqlalchemy import func, select

from wpw.core.counties import load_counties
from wpw.core.db import session_scope, upsert, utcnow
from wpw.core.models import RiverDischargeDaily, WeatherDaily
from wpw.ingestion.etl.base import BaseEtl, RunContext
from wpw.ingestion.http_client import ResilientClient

logger = logging.getLogger(__name__)

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
FLOOD_URL = "https://flood-api.open-meteo.com/v1/flood"

DAILY_VARIABLES = {
    "shortwave_radiation_sum": "radiation_mj_m2",
    "sunshine_duration": "sunshine_hours",
    "wind_speed_10m_mean": "wind_mean_kmh",
    "wind_speed_10m_max": "wind_max_kmh",
    "precipitation_sum": "precipitation_mm",
    "snowfall_sum": "snowfall_cm",
}
WEATHER_CHUNK = 8  # counties per archive request (~130 cost units per year of data)
RIVER_CHUNK = 60  # sampling points per flood request (1 variable: cheap)
OVERLAP_DAYS = 3
ARCHIVE_LAG_DAYS = 2  # the archive is complete up to about two days ago
COST_BUDGET_PER_MINUTE = 450  # stay well below the 600/minute limit


def _as_list(payload) -> list[dict]:
    """Open-Meteo answers an object for one location and a list for several."""
    return payload if isinstance(payload, list) else [payload]


def _chunks(items: list, size: int):
    for start in range(0, len(items), size):
        yield items[start : start + size]


class OpenMeteoEtl(BaseEtl):
    source = "openmeteo"

    def __init__(self, client: ResilientClient, *, history_days: int = 365, forecast_days: int = 7,
                 today: date | None = None, sleep=time.sleep):
        self.client = client
        self.history_days = history_days
        self.forecast_days = forecast_days
        self._today = today
        self._sleep = sleep

    @property
    def today(self) -> date:
        return self._today or date.today()

    # ------------------------------------------------------------------ helpers
    def _get(self, url: str, params: dict):
        payload = self.client.get_json(url, params)
        cost = float(self.client.last_headers.get("X-RateLimit-Cost", 1) or 1)
        pause = cost * 60 / COST_BUDGET_PER_MINUTE
        if pause > 0.5:
            self._sleep(pause)
        return _as_list(payload)

    def _start_date(self, model) -> date:
        """First date to fetch: full history unless every county already has data."""
        earliest = self.today - timedelta(days=self.history_days)
        with session_scope() as session:
            latest = session.execute(
                select(model.county_code, func.max(model.date)).where(model.is_forecast.is_(False))
                .group_by(model.county_code)
            ).all()
        if len(latest) < len(load_counties()):
            return earliest
        return max(earliest, min(d for _, d in latest) - timedelta(days=OVERLAP_DAYS))

    @staticmethod
    def _weather_rows(county_code: str, daily: dict, today: date) -> list[dict]:
        rows, now = [], utcnow()
        for index, day in enumerate(daily.get("time", [])):
            values = {column: daily.get(api_name, [None] * (index + 1))[index]
                      for api_name, column in DAILY_VARIABLES.items()}
            if all(v is None for v in values.values()):
                continue  # nothing useful for this day
            if values["sunshine_hours"] is not None:
                values["sunshine_hours"] = round(values["sunshine_hours"] / 3600, 2)  # seconds -> hours
            day_date = date.fromisoformat(day)
            rows.append({"county_code": county_code, "date": day_date, **values,
                         "is_forecast": day_date >= today, "updated_at": now})
        return rows

    # -------------------------------------------------------------------- steps
    def _fetch_weather(self, ctx: RunContext, url: str, step: str, extra: dict) -> None:
        counties = load_counties()
        for chunk in _chunks(counties, WEATHER_CHUNK):
            params = {
                "latitude": ",".join(str(c["lat"]) for c in chunk),
                "longitude": ",".join(str(c["lon"]) for c in chunk),
                "daily": ",".join(DAILY_VARIABLES),
                "timezone": "Europe/Madrid",
                **extra,
            }
            results = self._get(url, params)
            rows = [row for county, result in zip(chunk, results)
                    for row in self._weather_rows(county["code"], result.get("daily", {}), self.today)]
            with session_scope() as session:
                stored = upsert(session, WeatherDaily, rows, ["county_code", "date"])
            ctx.progress(f"{step}: {len(chunk)} counties", fetched=len(rows), stored=stored, step=step)

    def weather_archive(self, ctx: RunContext) -> None:
        start = self._start_date(WeatherDaily)
        end = self.today - timedelta(days=ARCHIVE_LAG_DAYS)
        if start > end:
            ctx.progress("archive already up to date", step="weather_archive")
            return
        self._fetch_weather(ctx, ARCHIVE_URL, "weather_archive",
                            {"start_date": start.isoformat(), "end_date": end.isoformat()})

    def weather_recent_and_forecast(self, ctx: RunContext) -> None:
        self._fetch_weather(ctx, FORECAST_URL, "weather_forecast",
                            {"past_days": ARCHIVE_LAG_DAYS + 1, "forecast_days": self.forecast_days})

    def river_discharge(self, ctx: RunContext) -> None:
        start = self._start_date(RiverDischargeDaily)
        end = self.today + timedelta(days=self.forecast_days)
        points = [(c["code"], lat, lon) for c in load_counties() for lat, lon in c["river_points"]]
        per_county: dict[tuple[str, str], list[float]] = defaultdict(list)
        fetched = 0
        for chunk in _chunks(points, RIVER_CHUNK):
            params = {
                "latitude": ",".join(str(p[1]) for p in chunk),
                "longitude": ",".join(str(p[2]) for p in chunk),
                "daily": "river_discharge",
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
            }
            results = self._get(FLOOD_URL, params)
            for (code, _, _), result in zip(chunk, results):
                daily = result.get("daily", {})
                for day, value in zip(daily.get("time", []), daily.get("river_discharge", [])):
                    if value is not None:
                        per_county[(code, day)].append(float(value))
                        fetched += 1
            ctx.progress(f"river_discharge: {len(chunk)} points", fetched=0, step="river_discharge")

        # Hydro resource of a county = flow of its main river, approximated by
        # the largest discharge among its sampling points on that day.
        now = utcnow()
        rows = [
            {"county_code": code, "date": date.fromisoformat(day),
             "discharge_max_m3s": round(max(values), 3), "discharge_mean_m3s": round(mean(values), 3),
             "points": len(values), "is_forecast": date.fromisoformat(day) >= self.today, "updated_at": now}
            for (code, day), values in per_county.items()
        ]
        with session_scope() as session:
            stored = upsert(session, RiverDischargeDaily, rows, ["county_code", "date"])
        ctx.progress("river_discharge stored", fetched=fetched, stored=stored, step="river_discharge")

    def run(self, ctx: RunContext) -> None:
        with ctx.step("weather_archive"):
            self.weather_archive(ctx)
        with ctx.step("weather_forecast"):
            self.weather_recent_and_forecast(ctx)
        with ctx.step("river_discharge"):
            self.river_discharge(ctx)
