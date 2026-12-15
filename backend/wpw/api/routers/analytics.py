"""Analytical endpoints (B2). Every answer carries ``data_quality``: how complete
and how old the data behind it is."""

from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from wpw.api.deps import CurrentUser, current_user, get_db
from wpw.api.errors import ApiError, error_responses
from wpw.api.examples import ok
from wpw.api.services import analytics as svc
from wpw.api.services.cache import analytics_cache
from wpw.core.config import Settings, get_settings
from wpw.core.models import County

router = APIRouter(prefix="/analytics", tags=["analytics"])

Technology = Literal["solar", "wind", "hydro"]
TechnologyOrAll = Literal["solar", "wind", "hydro", "all"]
MAX_PERIOD_DAYS = 3 * 366

WEATHER_METRICS = {
    "solar": ("radiation_mj_m2_day", "Mean daily shortwave radiation (MJ/m²/day)"),
    "sunshine": ("sunshine_hours_day", "Mean hours of sunshine per day"),
    "wind": ("wind_power_density_w_m2", "Wind power density at 10 m (W/m²) = ½·ρ·mean(v³)"),
    "wind_speed": ("wind_mean_kmh", "Mean daily wind speed at 10 m (km/h)"),
    "hydro": ("river_discharge_m3s", "Mean discharge of the main river (m³/s)"),
    "precipitation": ("precipitation_mm_year", "Precipitation, annualised (mm/year)"),
    "snowfall": ("snowfall_cm_year", "Snowfall, annualised (cm/year)"),
}


def period_params(
    date_from: date | None = Query(None, description="First day (YYYY-MM-DD). Default: 365 days before date_to"),
    date_to: date | None = Query(None, description="Last day (YYYY-MM-DD). Default: yesterday"),
) -> svc.Period:
    default = svc.default_period()
    end = date_to or default.end
    start = date_from or (end - timedelta(days=364))
    if start > end:
        raise ApiError(400, "date_from must be on or before date_to",
                       details=[{"field": "date_from", "message": "after date_to"}])
    if (end - start).days + 1 > MAX_PERIOD_DAYS:
        raise ApiError(400, f"The period cannot be longer than {MAX_PERIOD_DAYS} days")
    if end > date.today() + timedelta(days=16):
        raise ApiError(400, "date_to cannot be more than 16 days in the future")
    return svc.Period(start, end)


def paginate(items: list, page: int, limit: int) -> dict:
    total = len(items)
    return {"items": items[(page - 1) * limit: page * limit],
            "pagination": {"page": page, "limit": limit, "total": total, "pages": math.ceil(total / limit) if total else 0}}


def county_or_404(db: Session, code: str) -> County:
    county = db.get(County, code)
    if county is None:
        raise ApiError(404, f"County {code} not found")
    return county


def cached_scores(db: Session, period: svc.Period):
    return analytics_cache.get_or_compute(db, ("scores", period), lambda: svc.score_table(db, period))


def cached_quality(db: Session, settings: Settings, period: svc.Period | None, sources: tuple, weather=None,
                   river=None):
    return analytics_cache.get_or_compute(
        db, ("quality", period, sources, weather is not None, river is not None),
        lambda: svc.data_quality(db, settings, period, sources, weather, river))


# ----------------------------------------------------------- 1. weather only
@router.get("/weather/ranking", responses={**ok("weather_ranking"), **error_responses(400, 401)},
            summary="Rank counties by a weather resource (Open-Meteo only)")
def weather_ranking(
    metric: Literal["solar", "sunshine", "wind", "wind_speed", "hydro", "precipitation", "snowfall"] = "solar",
    order: Literal["desc", "asc"] = "desc",
    page: int = Query(1, ge=1),
    limit: int = Query(43, ge=1, le=100),
    period: svc.Period = Depends(period_params),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _: CurrentUser = Depends(current_user),
):
    """Average of the chosen weather metric over the period for every county, sorted.

    *How to read it*: ``value`` is in the unit given in ``meta.unit``; ``rank`` 1
    is the best county for that resource. Counties without data are listed last
    with ``value = null`` and named in ``data_quality``.
    """
    key, label = WEATHER_METRICS[metric]
    rows, weather, river = cached_scores(db, period)
    items = [{"code": r["code"], "name": r["name"], "value": r["resource"].get(key)} for r in rows]
    with_value = sorted((i for i in items if i["value"] is not None), key=lambda i: i["value"],
                        reverse=(order == "desc"))
    ranked = [{"rank": n, **i} for n, i in enumerate(with_value, 1)]
    ranked += [{"rank": None, **i} for i in items if i["value"] is None]
    return {**paginate(ranked, page, limit),
            "meta": {"metric": metric, "unit": label, "order": order, "period": period.as_dict()},
            "data_quality": cached_quality(db, settings, period, ("openmeteo",),
                                           weather, river if metric == "hydro" else None)}


@router.get("/counties/{code}/weather", responses={**ok("county_weather"), **error_responses(400, 401, 404)},
            summary="Weather and river history of one county (Open-Meteo only)")
def county_weather(
    code: str,
    granularity: Literal["day", "week", "month"] = "month",
    include_forecast: bool = Query(False, description="Add the next days of forecast (marked is_forecast)"),
    period: svc.Period = Depends(period_params),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _: CurrentUser = Depends(current_user),
):
    """Time series aligned by day, week (starting Monday) or month.

    Radiation, sunshine, wind and river flow are averaged over the bucket;
    precipitation and snowfall are summed; ``wind_max_kmh`` is the maximum.
    ``days`` says how many days of data each bucket contains (fewer than the
    bucket length = incomplete period).
    """
    if not (len(code) == 2 and code.isdigit()):
        raise ApiError(400, "County code must be two digits, e.g. 33")
    county = county_or_404(db, code)
    if include_forecast:
        period = svc.Period(period.start, max(period.end, date.today() + timedelta(days=7)))
    series = svc.weather_series(db, code, period, granularity, include_forecast)
    weather = svc.weather_resources(db, period)
    river = svc.river_resources(db, period)
    return {"county": {"code": county.code, "name": county.name},
            "series": series,
            "meta": {"granularity": granularity, "period": period.as_dict(),
                     "units": {"radiation_mj_m2": "MJ/m²/day", "sunshine_hours": "h/day", "wind_mean_kmh": "km/h",
                               "wind_max_kmh": "km/h", "precipitation_mm": "mm", "snowfall_cm": "cm",
                               "river_discharge_m3s": "m³/s"}},
            "data_quality": svc.data_quality(db, settings, period, ("openmeteo",),
                                             {code: weather[code]} if code in weather else {},
                                             {code: river[code]} if code in river else {}, scope={code})}


# ------------------------------------------------------------- 2. combined
@router.get("/potential-vs-installed", responses={**ok("potential_vs_installed"), **error_responses(400, 401)},
            summary="Natural potential against installed capacity, with their correlation (both sources)")
def potential_vs_installed(
    technology: Technology = "solar",
    period: svc.Period = Depends(period_params),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _: CurrentUser = Depends(current_user),
):
    """For each county: ``potential`` (0-1, from Open-Meteo), ``installed_mw`` and
    ``density_mw_km2`` (from ICAEN) and ``saturation`` (0-1).

    ``correlation.pearson_r`` is the Pearson coefficient between potential and
    installed density across counties: close to +1 means capacity is built
    where the resource is best; close to 0 means placement ignores the resource.
    """
    rows, weather, river = cached_scores(db, period)
    items = [{"code": r["code"], "name": r["name"], "potential": r["potential"][technology],
              "installed_mw": r["installed_mw"][technology], "density_mw_km2": r["density_mw_km2"][technology],
              "saturation": r["saturation"][technology], "opportunity": r["opportunity"][technology]}
             for r in rows]
    pairs = [(i["potential"], i["density_mw_km2"]) for i in items if i["potential"] is not None]
    r_value = svc.pearson([p for p, _ in pairs], [d for _, d in pairs])
    return {"items": items,
            "correlation": {"pearson_r": r_value, "counties": len(pairs),
                            "interpretation": svc.describe_correlation(r_value)},
            "meta": {"technology": technology, "period": period.as_dict(), "metrics": svc.METRIC_HELP},
            "data_quality": cached_quality(db, settings, period, svc.SOURCES, weather,
                                           river if technology == "hydro" else None)}


@router.get("/opportunity-ranking", responses={**ok("opportunity_ranking"), **error_responses(400, 401)},
            summary="Counties ranked by opportunity = potential × (1 − saturation) (both sources)")
def opportunity_ranking(
    technology: TechnologyOrAll = "all",
    min_score: float = Query(0, ge=0, le=1, description="Only counties with opportunity ≥ min_score"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    period: svc.Period = Depends(period_params),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _: CurrentUser = Depends(current_user),
):
    """Ranking used by the map. ``technology=all`` averages the three opportunities.

    Each item also returns the per-technology breakdown, so the client can
    explain *why* a county ranks high (good resource, little installed).
    """
    rows, weather, river = cached_scores(db, period)
    items = [{"code": r["code"], "name": r["name"], "score": r["opportunity"][technology],
              "opportunity": r["opportunity"], "potential": r["potential"], "saturation": r["saturation"],
              "installed_mw": r["installed_mw"]}
             for r in rows if r["opportunity"][technology] is not None and r["opportunity"][technology] >= min_score]
    items.sort(key=lambda i: i["score"], reverse=True)
    ranked = [{"rank": n, **i} for n, i in enumerate(items, 1)]
    return {**paginate(ranked, page, limit),
            "meta": {"technology": technology, "min_score": min_score, "period": period.as_dict(),
                     "metrics": svc.METRIC_HELP},
            "data_quality": cached_quality(db, settings, period, svc.SOURCES, weather, river)}


@router.get("/pipeline", responses={**ok("pipeline"), **error_responses(400, 401)},
            summary="Projects still in process against the natural potential (both sources)")
def pipeline(
    technology: Literal["solar", "wind"] = "wind",
    status: Literal["in_process", "authorised", "all"] = "all",
    period: svc.Period = Depends(period_params),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _: CurrentUser = Depends(current_user),
):
    """Matches the project pipeline (ICAEN wind farm / solar plant lists) with the
    potential (Open-Meteo). Each county gets a ``verdict``:

    * ``well_placed``: potential ≥ 0.5 and pipeline > 0
    * ``untapped``: potential ≥ 0.5 and nothing in the pipeline
    * ``weak_resource``: potential < 0.5 but projects are being processed
    * ``none``: low potential and no projects
    """
    statuses = ("in_process", "authorised") if status == "all" else (status,)
    rows, weather, river = cached_scores(db, period)
    pipe = svc.pipeline_capacity(db, statuses)
    items = []
    for r in rows:
        entry = pipe.get(r["code"], {}).get(technology, {"mw": 0.0, "projects": 0, "by_status": {}})
        pot = r["potential"][technology]
        if pot is None:
            verdict = "unknown"
        elif pot >= 0.5:
            verdict = "well_placed" if entry["mw"] > 0 else "untapped"
        else:
            verdict = "weak_resource" if entry["mw"] > 0 else "none"
        items.append({"code": r["code"], "name": r["name"], "potential": pot,
                      "installed_mw": r["installed_mw"][technology], "pipeline_mw": entry["mw"],
                      "pipeline_projects": entry["projects"], "pipeline_by_status": entry["by_status"],
                      "growth_pct": round(100 * entry["mw"] / r["installed_mw"][technology], 1)
                      if r["installed_mw"][technology] else None,
                      "verdict": verdict})
    items.sort(key=lambda i: i["pipeline_mw"], reverse=True)
    with_pipeline = [i for i in items if i["pipeline_mw"] > 0 and i["potential"] is not None]
    r_value = svc.pearson([i["potential"] for i in items if i["potential"] is not None],
                          [i["pipeline_mw"] for i in items if i["potential"] is not None])
    weighted = (sum(i["potential"] * i["pipeline_mw"] for i in with_pipeline) /
                sum(i["pipeline_mw"] for i in with_pipeline)) if with_pipeline else None
    return {"items": items,
            "summary": {"pipeline_mw": round(sum(i["pipeline_mw"] for i in items), 2),
                        "mw_weighted_potential": round(weighted, 3) if weighted is not None else None,
                        "pearson_r_potential_vs_pipeline": r_value,
                        "interpretation": svc.describe_correlation(r_value)},
            "meta": {"technology": technology, "statuses": list(statuses), "period": period.as_dict(),
                     "metrics": svc.METRIC_HELP},
            "data_quality": cached_quality(db, settings, period, svc.SOURCES, weather)}


@router.get("/summary", responses={**ok("summary"), **error_responses(400, 401)},
            summary="Catalonia overview: totals, best and most crowded counties per technology (both sources)")
def summary(
    top: int = Query(3, ge=1, le=10),
    period: svc.Period = Depends(period_params),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _: CurrentUser = Depends(current_user),
):
    """For each technology: installed MW in Catalonia, the ``top`` counties by
    opportunity and the ``top`` most crowded (highest saturation)."""
    rows, weather, river = cached_scores(db, period)
    per_tech = {}
    for t in svc.TECHNOLOGIES:
        scored = [r for r in rows if r["opportunity"][t] is not None]
        per_tech[t] = {
            "installed_mw": round(sum(r["installed_mw"][t] for r in rows), 2),
            "best_opportunities": [{"code": r["code"], "name": r["name"], "opportunity": r["opportunity"][t],
                                    "potential": r["potential"][t]}
                                   for r in sorted(scored, key=lambda r: r["opportunity"][t], reverse=True)[:top]],
            "most_crowded": [{"code": r["code"], "name": r["name"], "saturation": r["saturation"][t],
                              "density_mw_km2": r["density_mw_km2"][t]}
                             for r in sorted(rows, key=lambda r: r["saturation"][t], reverse=True)[:top]],
        }
    best_all = sorted((r for r in rows if r["opportunity"]["all"] is not None),
                      key=lambda r: r["opportunity"]["all"], reverse=True)[:top]

    def avg(key):
        values = [r["resource"].get(key) for r in rows if r["resource"].get(key) is not None]
        return round(sum(values) / len(values), 2) if values else None

    return {"technologies": per_tech,
            "best_overall": [{"code": r["code"], "name": r["name"], "opportunity": r["opportunity"]["all"]}
                             for r in best_all],
            "catalonia_average": {"radiation_mj_m2_day": avg("radiation_mj_m2_day"),
                                  "wind_power_density_w_m2": avg("wind_power_density_w_m2"),
                                  "river_discharge_m3s": avg("river_discharge_m3s"),
                                  "precipitation_mm_year": avg("precipitation_mm_year")},
            "meta": {"period": period.as_dict(), "metrics": svc.METRIC_HELP},
            "data_quality": cached_quality(db, settings, period, svc.SOURCES, weather, river)}


@router.get("/counties/{code}/profile", responses={**ok("county_profile"), **error_responses(400, 401, 404)},
            summary="Everything about one county: resources, scores, ranks, capacity trend, projects (both sources)")
def county_profile(
    code: str,
    period: svc.Period = Depends(period_params),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _: CurrentUser = Depends(current_user),
):
    """``rank`` is the position among the 43 counties (1 = best opportunity).
    ``capacity_trend`` aligns ICAEN capacity by year: new self-consumption MW
    per start year, and the yearly snapshot of the production register."""
    if not (len(code) == 2 and code.isdigit()):
        raise ApiError(400, "County code must be two digits, e.g. 33")
    county = county_or_404(db, code)
    rows, weather, river = cached_scores(db, period)
    row = next(r for r in rows if r["code"] == code)
    ranks = {}
    for t in (*svc.TECHNOLOGIES, "all"):
        ordered = sorted((r for r in rows if r["opportunity"][t] is not None),
                         key=lambda r: r["opportunity"][t], reverse=True)
        ranks[t] = next((n for n, r in enumerate(ordered, 1) if r["code"] == code), None)
    return {"county": {"code": county.code, "name": county.name, "capital": county.capital,
                       "area_km2": county.area_km2, "lat": county.lat, "lon": county.lon},
            "resource": row["resource"], "potential": row["potential"], "installed_mw": row["installed_mw"],
            "density_mw_km2": row["density_mw_km2"], "saturation": row["saturation"],
            "opportunity": row["opportunity"], "rank": ranks,
            "capacity_trend": svc.capacity_trend(db, code),
            "projects": svc.projects_in_county(db, code),
            "meta": {"period": period.as_dict(), "metrics": svc.METRIC_HELP},
            "data_quality": svc.data_quality(db, settings, period, svc.SOURCES,
                                             {code: weather[code]} if code in weather else {},
                                             {code: river[code]} if code in river else {}, scope={code})}
