"""Cross-source analysis of weather (Open-Meteo) and installed plants (ICAEN).

Formulas (see docs/analytics.md for the full explanation):

* Resource per county over a period (daily values averaged):
  - solar  = mean daily shortwave radiation, MJ/m²/day
  - wind   = wind power density at 10 m, W/m² = ½·ρ·mean(v³), ρ = 1.225 kg/m³,
             v = daily mean wind speed in m/s (the cube favours windy days)
  - hydro  = mean of the daily discharge of the county's main river, m³/s
* Potential (0-1) = min-max normalisation of the resource across the 43
  counties (hydro on log(1+Q), because river flows span four orders of magnitude).
* Installed density = installed MW / county area (km²).
  Saturation (0-1) = density / highest density in Catalonia.
* Opportunity (0-1) = potential × (1 − saturation): high when the resource is
  good and little is built; low when either the resource is poor or the county
  is already crowded. ``all`` is the mean of the three technologies.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import and_, case, func, select
from sqlalchemy.orm import Session

from wpw.core.config import Settings
from wpw.core.db import aware
from wpw.core.models import CapacityAggregate, County, EnergyProject, EtlRun, RiverDischargeDaily, WeatherDaily

TECHNOLOGIES = ("solar", "wind", "hydro")
AIR_DENSITY = 1.225
SOURCES = ("openmeteo", "icaen")

SOURCE_NOTES = {
    "openmeteo": [
        "Weather is sampled at one representative point per county (ERA5 reanalysis for the past, "
        "forecast model for the last days and the next week).",
        "River discharge comes from the GloFAS model (5 km grid); the county value is the largest "
        "flow among several sampling points, as a proxy for its main river.",
    ],
    "icaen": [
        "Hydropower capacity comes from the register of production plants, which ends in 2023.",
        "Solar capacity = self-consumption register + solar plants in service; large plants built "
        "after 2023 outside these datasets may be missing, so solar figures can be slightly low.",
        "Self-consumption powers above the plausible maximum of their use (100 kW for homes, 1 MW otherwise) "
        "are treated as unit errors and imputed with the mean plausible power of that use.",
    ],
}

METRIC_HELP = {
    "potential": "0-1. Quality of the natural resource compared with the other counties (1 = best in Catalonia).",
    "installed_mw": "Megawatts already in service in the county.",
    "density_mw_km2": "Installed MW per km² of county area, so big and small counties are comparable.",
    "saturation": "0-1. Installed density relative to the 90th percentile of the counties with capacity (1 = among the most crowded).",
    "opportunity": "0-1. potential × (1 − saturation). High = good resource and little built yet.",
    "pipeline_mw": "MW of projects still in process or authorised but not yet in service.",
}


@dataclass(frozen=True)
class Period:
    start: date
    end: date

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    def as_dict(self) -> dict:
        return {"date_from": self.start.isoformat(), "date_to": self.end.isoformat(), "days": self.days}


def default_period(today: date | None = None) -> Period:
    end = (today or date.today()) - timedelta(days=1)
    return Period(end - timedelta(days=364), end)


# ----------------------------------------------------------------- statistics
def normalise(values: dict[str, float | None], log: bool = False) -> dict[str, float | None]:
    """Min-max normalisation to 0-1 (None stays None; all equal -> 0.5)."""
    transformed = {k: (math.log1p(v) if log else v) for k, v in values.items() if v is not None}
    if not transformed:
        return {k: None for k in values}
    low, high = min(transformed.values()), max(transformed.values())
    span = high - low
    return {k: (None if k not in transformed else round((transformed[k] - low) / span, 4) if span else 0.5)
            for k in values}


def saturation_reference(densities: list[float]) -> float:
    """90th percentile of the densities above zero (0 if nothing is installed).

    Dividing by the maximum would let a single extreme county make all the others
    look empty; the 90th percentile keeps the scale meaningful and the few most
    built-up counties are simply clamped to 1.
    """
    positive = sorted(d for d in densities if d > 0)
    return positive[math.ceil(0.9 * len(positive)) - 1] if positive else 0.0


def pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3:
        return None
    mean_x, mean_y = sum(xs) / len(xs), sum(ys) / len(ys)
    cov = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    var_x = sum((x - mean_x) ** 2 for x in xs)
    var_y = sum((y - mean_y) ** 2 for y in ys)
    if var_x == 0 or var_y == 0:
        return None
    return round(cov / math.sqrt(var_x * var_y), 3)


def describe_correlation(r: float | None) -> str:
    if r is None:
        return "Not enough data to compute a correlation."
    strength = "no clear" if abs(r) < 0.2 else "a weak" if abs(r) < 0.4 else "a moderate" if abs(r) < 0.7 else "a strong"
    direction = "positive" if r > 0 else "negative"
    if abs(r) < 0.2:
        return f"r = {r}: {strength} relation; installations are not placed where the resource is best."
    meaning = ("counties with a better resource tend to have more installed"
               if r > 0 else "counties with a better resource tend to have less installed")
    return f"r = {r}: {strength} {direction} relation; {meaning}."


# --------------------------------------------------------------- data access
def counties(session: Session) -> dict[str, County]:
    return {c.code: c for c in session.scalars(select(County).order_by(County.code))}


def weather_resources(session: Session, period: Period) -> dict[str, dict]:
    v = WeatherDaily.wind_mean_kmh / 3.6  # km/h -> m/s
    rows = session.execute(
        select(
            WeatherDaily.county_code,
            func.count(),
            func.avg(WeatherDaily.radiation_mj_m2),
            func.avg(WeatherDaily.sunshine_hours),
            func.avg(WeatherDaily.wind_mean_kmh),
            func.avg(v * v * v),
            func.avg(WeatherDaily.precipitation_mm),
            func.avg(WeatherDaily.snowfall_cm),
            func.max(WeatherDaily.wind_max_kmh),
        )
        .where(WeatherDaily.date.between(period.start, period.end), WeatherDaily.is_forecast.is_(False))
        .group_by(WeatherDaily.county_code)
    ).all()
    result = {}
    for code, days, radiation, sunshine, wind, wind_cubed, rain, snow, gust in rows:
        result[code] = {
            "days": days,
            "radiation_mj_m2_day": _round(radiation, 2),
            "sunshine_hours_day": _round(sunshine, 2),
            "wind_mean_kmh": _round(wind, 2),
            "wind_power_density_w_m2": _round(0.5 * AIR_DENSITY * wind_cubed if wind_cubed is not None else None, 2),
            "precipitation_mm_year": _round(rain * 365 if rain is not None else None, 1),
            "snowfall_cm_year": _round(snow * 365 if snow is not None else None, 1),
            "wind_max_kmh": _round(gust, 1),
        }
    return result


def river_resources(session: Session, period: Period) -> dict[str, dict]:
    rows = session.execute(
        select(RiverDischargeDaily.county_code, func.count(), func.avg(RiverDischargeDaily.discharge_max_m3s))
        .where(RiverDischargeDaily.date.between(period.start, period.end),
               RiverDischargeDaily.is_forecast.is_(False))
        .group_by(RiverDischargeDaily.county_code)
    ).all()
    return {code: {"days": days, "river_discharge_m3s": _round(flow, 2)} for code, days, flow in rows}


def latest_register_year(session: Session) -> int | None:
    return session.scalar(select(func.max(CapacityAggregate.year))
                          .where(CapacityAggregate.dataset == "production_register"))


def installed_capacity(session: Session) -> dict[str, dict[str, float]]:
    """MW in service per county and technology (see SOURCE_NOTES for the datasets used)."""
    result: dict[str, dict[str, float]] = {}

    def add(code: str, key: str, mw: float | None) -> None:
        entry = result.setdefault(code, {"solar": 0.0, "wind": 0.0, "hydro": 0.0,
                                         "solar_self_consumption": 0.0, "solar_plants": 0.0})
        entry[key] = entry.get(key, 0.0) + float(mw or 0)

    for code, mw in session.execute(
        select(CapacityAggregate.county_code, func.sum(CapacityAggregate.capacity_mw))
        .where(CapacityAggregate.dataset == "self_consumption", CapacityAggregate.technology == "solar")
        .group_by(CapacityAggregate.county_code)
    ):
        add(code, "solar", mw)
        add(code, "solar_self_consumption", mw)

    for code, tech, mw in session.execute(
        select(EnergyProject.county_code, EnergyProject.technology, func.sum(EnergyProject.capacity_mw))
        .where(EnergyProject.status == "in_service")
        .group_by(EnergyProject.county_code, EnergyProject.technology)
    ):
        add(code, tech, mw)
        if tech == "solar":
            add(code, "solar_plants", mw)

    year = latest_register_year(session)
    if year:
        for code, mw in session.execute(
            select(CapacityAggregate.county_code, func.sum(CapacityAggregate.capacity_mw))
            .where(CapacityAggregate.dataset == "production_register", CapacityAggregate.technology == "hydro",
                   CapacityAggregate.year == year)
            .group_by(CapacityAggregate.county_code)
        ):
            add(code, "hydro", mw)
    return {code: {k: round(v, 3) for k, v in values.items()} for code, values in result.items()}


def pipeline_capacity(session: Session, statuses: tuple[str, ...]) -> dict[str, dict[str, dict]]:
    rows = session.execute(
        select(EnergyProject.county_code, EnergyProject.technology, EnergyProject.status,
               func.sum(EnergyProject.capacity_mw), func.count(func.distinct(EnergyProject.project_id)))
        .where(EnergyProject.status.in_(statuses))
        .group_by(EnergyProject.county_code, EnergyProject.technology, EnergyProject.status)
    ).all()
    result: dict[str, dict[str, dict]] = {}
    for code, tech, status, mw, n in rows:
        entry = result.setdefault(code, {}).setdefault(tech, {"mw": 0.0, "projects": 0, "by_status": {}})
        entry["mw"] = round(entry["mw"] + float(mw or 0), 3)
        entry["projects"] += n
        entry["by_status"][status] = round(float(mw or 0), 3)
    return result


# --------------------------------------------------------------- data quality
def source_freshness(session: Session, settings: Settings) -> dict[str, dict]:
    now = datetime.now(timezone.utc)
    thresholds = {"openmeteo": settings.openmeteo_stale_hours, "icaen": settings.icaen_stale_hours}
    result = {}
    for source in SOURCES:
        last_ok = aware(session.scalar(select(func.max(EtlRun.finished_at)).where(
            EtlRun.source == source, EtlRun.status.in_(("succeeded", "partial")))))
        last_failed = session.execute(
            select(EtlRun.finished_at, EtlRun.error_message).where(EtlRun.source == source, EtlRun.status == "failed")
            .order_by(EtlRun.finished_at.desc()).limit(1)).first()
        age = round((now - last_ok).total_seconds() / 3600, 1) if last_ok else None
        result[source] = {
            "last_successful_run": last_ok.isoformat() if last_ok else None,
            "age_hours": age,
            "stale": age is None or age > thresholds[source],
            "last_error": last_failed[1] if last_failed else None,
            "last_error_at": aware(last_failed[0]).isoformat() if last_failed and last_failed[0] else None,
        }
    return result


def data_quality(session: Session, settings: Settings, period: Period | None, sources: tuple[str, ...],
                 weather: dict | None = None, river: dict | None = None, scope: set[str] | None = None) -> dict:
    """Says explicitly which source or period is incomplete and how old the data is.

    ``scope`` limits the coverage check to some counties (e.g. one county page)."""
    freshness = source_freshness(session, settings)
    all_codes = scope or set(counties(session))
    warnings: list[str] = []
    coverage: dict[str, dict] = {}

    if "openmeteo" in sources and period is not None:
        for name, values in (("weather", weather), ("river_discharge", river)):
            if values is None:
                continue
            days = {code: v["days"] for code, v in values.items()}
            missing = sorted(all_codes - set(days))
            incomplete = sorted(code for code, d in days.items() if d < 0.9 * period.days)
            model = WeatherDaily if name == "weather" else RiverDischargeDaily
            first, last = session.execute(select(func.min(model.date), func.max(model.date)).where(
                model.date.between(period.start, period.end), model.is_forecast.is_(False),
                model.county_code.in_(all_codes))).one()
            coverage[name] = {
                "expected_days": period.days,
                "available_from": first.isoformat() if first else None,
                "available_to": last.isoformat() if last else None,
                "counties_without_data": missing,
                "counties_below_90pct": incomplete,
                "complete": not missing and not incomplete,
            }
            if missing:
                warnings.append(f"{name}: no data for {len(missing)} counties in the period: {', '.join(missing[:10])}")
            if incomplete:
                warnings.append(f"{name}: less than 90 % of the days for counties {', '.join(incomplete[:10])}")
            if first and first > period.start:
                warnings.append(f"{name}: data starts on {first}, after the requested start {period.start}")
            if last and last < period.end:
                warnings.append(f"{name}: data ends on {last}, before the requested end {period.end}")

    if "icaen" in sources:
        year = latest_register_year(session)
        coverage["installations"] = {"production_register_last_year": year,
                                     "has_projects": session.scalar(select(func.count()).select_from(EnergyProject)) > 0}
        if not coverage["installations"]["has_projects"]:
            warnings.append("installations: no ICAEN data stored yet; installed capacity is reported as 0")

    for source in sources:
        info = freshness[source]
        if info["last_successful_run"] is None:
            warnings.append(f"{source}: never ingested successfully")
        elif info["stale"]:
            warnings.append(f"{source}: data is {info['age_hours']} h old (source may be down); serving stored data")

    return {
        "complete": not warnings,
        "warnings": warnings,
        "sources": {s: freshness[s] for s in sources},
        "coverage": coverage,
        "notes": [note for s in sources for note in SOURCE_NOTES[s]],
    }


# ------------------------------------------------------------------ the table
def score_table(session: Session, period: Period) -> tuple[list[dict], dict, dict]:
    """Per-county resources, potential, installed capacity, saturation and opportunity."""
    county_map = counties(session)
    weather = weather_resources(session, period)
    river = river_resources(session, period)
    installed = installed_capacity(session)

    raw = {
        "solar": {c: weather.get(c, {}).get("radiation_mj_m2_day") for c in county_map},
        "wind": {c: weather.get(c, {}).get("wind_power_density_w_m2") for c in county_map},
        "hydro": {c: river.get(c, {}).get("river_discharge_m3s") for c in county_map},
    }
    potential = {t: normalise(raw[t], log=(t == "hydro")) for t in TECHNOLOGIES}
    density = {t: {c: installed.get(c, {}).get(t, 0.0) / county_map[c].area_km2 for c in county_map}
               for t in TECHNOLOGIES}
    reference = {t: saturation_reference(list(density[t].values())) for t in TECHNOLOGIES}

    rows = []
    for code, county in county_map.items():
        row = {"code": code, "name": county.name, "area_km2": county.area_km2,
               "resource": {**weather.get(code, {}), **river.get(code, {})},
               "potential": {}, "installed_mw": {}, "density_mw_km2": {}, "saturation": {}, "opportunity": {}}
        row["resource"].pop("days", None)
        for t in TECHNOLOGIES:
            sat = min(1.0, density[t][code] / reference[t]) if reference[t] else 0.0
            pot = potential[t][code]
            row["potential"][t] = pot
            row["installed_mw"][t] = round(installed.get(code, {}).get(t, 0.0), 3)
            row["density_mw_km2"][t] = round(density[t][code], 5)
            row["saturation"][t] = round(sat, 4)
            row["opportunity"][t] = None if pot is None else round(pot * (1 - sat), 4)
        values = [v for v in row["opportunity"].values() if v is not None]
        row["opportunity"]["all"] = round(sum(values) / len(values), 4) if values else None
        rows.append(row)
    return rows, weather, river


def _round(value, digits):
    return None if value is None else round(float(value), digits)


def weather_series(session: Session, code: str, period: Period, granularity: str,
                   include_forecast: bool) -> list[dict]:
    weather_filter = [WeatherDaily.county_code == code, WeatherDaily.date.between(period.start, period.end)]
    river_filter = [RiverDischargeDaily.county_code == code,
                    RiverDischargeDaily.date.between(period.start, period.end)]
    if not include_forecast:
        weather_filter.append(WeatherDaily.is_forecast.is_(False))
        river_filter.append(RiverDischargeDaily.is_forecast.is_(False))
    days: dict[date, dict] = {}
    for w in session.scalars(select(WeatherDaily).where(and_(*weather_filter))):
        days.setdefault(w.date, {}).update(
            radiation_mj_m2=w.radiation_mj_m2, sunshine_hours=w.sunshine_hours, wind_mean_kmh=w.wind_mean_kmh,
            wind_max_kmh=w.wind_max_kmh, precipitation_mm=w.precipitation_mm, snowfall_cm=w.snowfall_cm,
            is_forecast=w.is_forecast)
    for r in session.scalars(select(RiverDischargeDaily).where(and_(*river_filter))):
        days.setdefault(r.date, {}).update(river_discharge_m3s=r.discharge_max_m3s,
                                           is_forecast=r.is_forecast or days.get(r.date, {}).get("is_forecast", False))

    def bucket(day: date) -> date:
        if granularity == "week":
            return day - timedelta(days=day.weekday())
        if granularity == "month":
            return day.replace(day=1)
        return day

    groups: dict[date, list[dict]] = {}
    for day in sorted(days):
        groups.setdefault(bucket(day), []).append(days[day])

    sums = ("precipitation_mm", "snowfall_cm")
    series = []
    for start, items in groups.items():
        point = {"period_start": start.isoformat(), "days": len(items),
                 "is_forecast": any(i.get("is_forecast") for i in items)}
        for key in ("radiation_mj_m2", "sunshine_hours", "wind_mean_kmh", "wind_max_kmh", "precipitation_mm",
                    "snowfall_cm", "river_discharge_m3s"):
            values = [i[key] for i in items if i.get(key) is not None]
            if not values:
                point[key] = None
            elif key in sums:
                point[key] = round(sum(values), 2)
            elif key == "wind_max_kmh":
                point[key] = round(max(values), 2)
            else:
                point[key] = round(sum(values) / len(values), 2)
        series.append(point)
    return series


def capacity_trend(session: Session, code: str | None, technology: str | None = None) -> dict[str, list[dict]]:
    """Yearly capacity: new self-consumption MW per year and production-register snapshots."""
    filters = []
    if code:
        filters.append(CapacityAggregate.county_code == code)
    if technology:
        filters.append(CapacityAggregate.technology == technology)
    rows = session.execute(
        select(CapacityAggregate.dataset, CapacityAggregate.technology, CapacityAggregate.year,
               func.sum(CapacityAggregate.capacity_mw), func.sum(CapacityAggregate.installations))
        .where(*filters)
        .group_by(CapacityAggregate.dataset, CapacityAggregate.technology, CapacityAggregate.year)
        .order_by(CapacityAggregate.year)
    ).all()
    result: dict[str, list[dict]] = {}
    for dataset, tech, year, mw, n in rows:
        result.setdefault(f"{dataset}:{tech}", []).append(
            {"year": year or None, "capacity_mw": round(float(mw or 0), 3), "installations": int(n or 0)})
    return result


def projects_in_county(session: Session, code: str) -> list[dict]:
    order = case((EnergyProject.status == "in_service", 0), (EnergyProject.status == "authorised", 1),
                 (EnergyProject.status == "in_process", 2), else_=3)
    return [
        {"dataset": p.dataset, "project_id": p.project_id, "name": p.name, "technology": p.technology,
         "municipality": p.municipality, "capacity_mw": p.capacity_mw, "total_capacity_mw": p.total_capacity_mw,
         "status": p.status, "status_raw": p.status_raw, "holder": p.holder}
        for p in session.scalars(select(EnergyProject).where(EnergyProject.county_code == code)
                                 .order_by(order, EnergyProject.capacity_mw.desc()))
    ]
