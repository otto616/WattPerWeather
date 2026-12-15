from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.analytics.service import Analytics
from app.db.session import get_session
from app.deps import require_user

Tech = Literal["solar", "wind", "hydro"]
MAX_RANGE_DAYS = 400

router = APIRouter(prefix="/analytics", tags=["analytics"], dependencies=[Depends(require_user)])


def get_analytics(session: Session = Depends(get_session)) -> Analytics:
    return Analytics(session)


def _wrap(a: Analytics, data, missing: list[str]) -> dict:
    return {"data": data, "data_quality": a.data_quality(missing)}


def _zone(a: Analytics, code: str) -> None:
    if code not in a.zones:
        raise HTTPException(404, f"Unknown county '{code}'")


@router.get("/ranking", summary="Counties ranked by natural resource")
def ranking(date: date = Query(..., description="Day, YYYY-MM-DD"), tech: Tech = Query(...),
            a: Analytics = Depends(get_analytics)) -> dict:
    """Open-Meteo only. `index` goes from 0 (poor) to 1 (excellent) for the chosen technology."""
    return _wrap(a, *a.ranking(tech, date))


@router.get("/opportunity-ranking", summary="Counties ranked by opportunity (resource x free capacity)")
def opportunity_ranking(date: date = Query(...), tech: Tech = Query(...),
                        a: Analytics = Depends(get_analytics)) -> dict:
    """Combines Open-Meteo (resource) with the Generalitat data (installed power per km2)."""
    return _wrap(a, *a.opportunity_ranking(tech, date))


@router.get("/pipeline", summary="Projects in process versus resource")
def pipeline(date: date = Query(...), tech: Tech = Query(...), a: Analytics = Depends(get_analytics)) -> dict:
    """Counties with planned (authorised or in process) projects, with their resource index."""
    return _wrap(a, *a.pipeline(tech, date))


@router.get("/summary", summary="Catalonia at a glance")
def summary(date: date = Query(...), a: Analytics = Depends(get_analytics)) -> dict:
    """Best opportunity and most saturated county for each technology."""
    return _wrap(a, *a.summary(date))


@router.get("/zones/{zone}/potential-vs-installed", summary="Resource versus installed capacity of a county")
def potential_vs_installed(zone: str, date: date = Query(...), tech: Tech = Query(...),
                           a: Analytics = Depends(get_analytics)) -> dict:
    _zone(a, zone)
    return _wrap(a, *a.potential_vs_installed(zone, tech, date))


@router.get("/zones/{zone}/timeseries", summary="Resource index of a county over time")
def timeseries(zone: str, date_from: date = Query(..., alias="from"), date_to: date = Query(..., alias="to"),
               tech: Tech = Query(...), a: Analytics = Depends(get_analytics)) -> dict:
    _zone(a, zone)
    if date_from > date_to:
        raise HTTPException(422, "'from' must not be after 'to'")
    if (date_to - date_from).days > MAX_RANGE_DAYS:
        raise HTTPException(422, f"The range cannot exceed {MAX_RANGE_DAYS} days")
    return _wrap(a, *a.timeseries(zone, tech, date_from, date_to))
