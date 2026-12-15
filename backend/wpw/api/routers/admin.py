"""Admin dashboard data: raw stored data and platform usage statistics."""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from wpw.api.deps import CurrentUser, get_db, require_admin
from wpw.api.errors import ApiError, error_responses
from wpw.api.examples import ok
from wpw.api.services.cache import analytics_cache
from wpw.core.db import iso
from wpw.core.models import CapacityAggregate, EnergyProject, RequestLog, RiverDischargeDaily, User, WeatherDaily

router = APIRouter(prefix="/admin", tags=["admin"])

RAW_DATASETS = {
    "weather_daily": WeatherDaily,
    "river_discharge_daily": RiverDischargeDaily,
    "energy_projects": EnergyProject,
    "capacity_aggregates": CapacityAggregate,
}


def _row(obj) -> dict:
    out = {}
    for column in obj.__table__.columns:
        value = getattr(obj, column.name)
        out[column.name] = iso(value) if isinstance(value, datetime) else (
            value.isoformat() if isinstance(value, date) else value)
    return out


@router.get("/raw/{dataset}", responses={**ok("admin_raw"), **error_responses(400, 401, 403)},
            summary="Browse the stored data of each source (admin only)")
def raw_data(
    dataset: Literal["weather_daily", "river_discharge_daily", "energy_projects", "capacity_aggregates"],
    county: str | None = Query(None, pattern=r"^\d{2}$"),
    date_from: date | None = None,
    date_to: date | None = None,
    technology: Literal["solar", "wind", "hydro"] | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    model = RAW_DATASETS[dataset]
    query = select(model)
    if county:
        query = query.where(model.county_code == county)
    if hasattr(model, "date"):
        if date_from:
            query = query.where(model.date >= date_from)
        if date_to:
            query = query.where(model.date <= date_to)
        order = [model.date.desc(), model.county_code]
    else:
        if date_from or date_to:
            raise ApiError(400, f"{dataset} has no date column")
        order = [model.county_code]
    if technology:
        if not hasattr(model, "technology"):
            raise ApiError(400, f"{dataset} has no technology column")
        query = query.where(model.technology == technology)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(*order).offset((page - 1) * limit).limit(limit)).all()
    return {"items": [_row(r) for r in rows],
            "pagination": {"page": page, "limit": limit, "total": total, "pages": math.ceil(total / limit)}}


@router.get("/usage", responses={**ok("admin_usage"), **error_responses(400, 401, 403)},
            summary="Platform usage: requests per endpoint and per user, error rates, latency (admin only)")
def usage(
    hours: int = Query(24, ge=1, le=24 * 30),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    """``error_rate`` = share of responses with status ≥ 400 (``server_error_rate``:
    ≥ 500). Latencies are measured inside the API, in milliseconds."""
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    window = RequestLog.ts >= since
    is_error = case((RequestLog.status >= 400, 1), else_=0)
    is_server_error = case((RequestLog.status >= 500, 1), else_=0)

    total, errors, server_errors, avg_ms = db.execute(
        select(func.count(), func.sum(is_error), func.sum(is_server_error), func.avg(RequestLog.duration_ms))
        .where(window)).one()
    total = total or 0

    per_endpoint = [
        {"method": m, "path": p, "requests": n, "errors": int(e or 0),
         "error_rate": round((e or 0) / n, 4) if n else 0, "avg_ms": round(a or 0, 1), "max_ms": round(x or 0, 1)}
        for m, p, n, e, a, x in db.execute(
            select(RequestLog.method, RequestLog.path, func.count(), func.sum(is_error),
                   func.avg(RequestLog.duration_ms), func.max(RequestLog.duration_ms))
            .where(window).group_by(RequestLog.method, RequestLog.path).order_by(func.count().desc()))
    ]
    if db.get_bind().dialect.name == "postgresql":
        percentiles = dict(
            ((m, p), (round(p50 or 0, 1), round(p95 or 0, 1))) for m, p, p50, p95 in db.execute(
                select(RequestLog.method, RequestLog.path,
                       func.percentile_cont(0.5).within_group(RequestLog.duration_ms),
                       func.percentile_cont(0.95).within_group(RequestLog.duration_ms))
                .where(window).group_by(RequestLog.method, RequestLog.path)))
        for item in per_endpoint:
            item["p50_ms"], item["p95_ms"] = percentiles.get((item["method"], item["path"]), (None, None))

    per_user = [
        {"user_id": uid, "email": email, "requests": n, "errors": int(e or 0)}
        for uid, email, n, e in db.execute(
            select(RequestLog.user_id, User.email, func.count(), func.sum(is_error))
            .join(User, User.id == RequestLog.user_id, isouter=True)
            .where(window).group_by(RequestLog.user_id, User.email).order_by(func.count().desc()).limit(50))
    ]
    by_status = {str(s): n for s, n in db.execute(
        select(RequestLog.status, func.count()).where(window).group_by(RequestLog.status))}

    hour_bucket = (func.date_trunc("hour", RequestLog.ts) if db.get_bind().dialect.name == "postgresql"
                   else func.strftime("%Y-%m-%dT%H:00:00", RequestLog.ts))
    timeline = [{"hour": str(h), "requests": n, "errors": int(e or 0)} for h, n, e in db.execute(
        select(hour_bucket.label("h"), func.count(), func.sum(is_error)).where(window)
        .group_by("h").order_by("h"))]

    return {"window_hours": hours,
            "totals": {"requests": total, "errors": int(errors or 0),
                       "error_rate": round((errors or 0) / total, 4) if total else 0,
                       "server_error_rate": round((server_errors or 0) / total, 4) if total else 0,
                       "avg_ms": round(avg_ms or 0, 1), "by_status": by_status},
            "per_endpoint": per_endpoint, "per_user": per_user, "timeline": timeline,
            "analytics_cache": analytics_cache.stats()}
