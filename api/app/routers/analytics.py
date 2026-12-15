from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.analytics.cache import cache
from app.analytics.service import Analytics
from app.db.session import get_session
from app.deps import require_user
from app.routers import examples as ex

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


def _cached(key: tuple, compute):
    """Els resultats només canvien quan un ETL acaba; veure app.analytics.cache."""
    return cache.get_or_compute(key, compute)


@router.get("/ranking", summary="Counties ranked by natural resource", responses=ex.ok(ex.RANKING))
def ranking(date: date = Query(..., description="Day, YYYY-MM-DD"), tech: Tech = Query(...),
            a: Analytics = Depends(get_analytics)) -> dict:
    """Ranks the counties by the natural resource of one technology on a given day, using Open-Meteo only.

    Solar: daily radiation relative to a reference of 7 kWh/m2. Wind: capacity factor of a simplified turbine power curve at 100 m. Hydro: percentile of the river discharge against its own history. Counties without data that day are left out and listed in `data_quality.missing`.

    How to read the numbers: `index` goes from 0 (poor) to 1 (excellent) and is only meant to compare counties with each other. `data_quality` says whether the answer is complete, what is missing and how recent each source is.
    """
    return _cached(("ranking", date, tech), lambda: _wrap(a, *a.ranking(tech, date)))


@router.get("/opportunity-ranking", summary="Counties ranked by opportunity (resource x free capacity)", responses=ex.ok(ex.OPPORTUNITY))
def opportunity_ranking(date: date = Query(...), tech: Tech = Query(...),
                        a: Analytics = Depends(get_analytics)) -> dict:
    """Combines Open-Meteo (resource) with the Generalitat data (installed power per km2).

    `saturation` is the installed power per km2 relative to the 90th percentile of all counties, from 0 (nothing installed) to 1 (as crowded as the most crowded counties). `opportunity` = `resource_index` x (1 - `saturation`): a lot of resource and little installed gives a high value. Example: resource 0.8 and saturation 0.25 give 0.6; with saturation 0.9 only 0.08. It is a guide to compare counties, not an investment study. `data_quality` states how old the installed-capacity data is (the hydro and photovoltaic registry reaches 2023).
    """
    return _cached(("opportunity", date, tech), lambda: _wrap(a, *a.opportunity_ranking(tech, date)))


@router.get("/pipeline", summary="Projects in process versus resource", responses=ex.ok(ex.PIPELINE))
def pipeline(date: date = Query(...), tech: Tech = Query(...), a: Analytics = Depends(get_analytics)) -> dict:
    """Counties with planned projects (authorised or in process), compared with their natural resource.

    `planned_kw` and `planned_n` are the power and number of planned projects; `in_service_kw` is what is already running. A county with a lot of planned power and a low `resource_index` may be saturating; one with a high index and no projects is an open opportunity. Only wind and solar have planned-project data; for hydro the list is empty and `data_quality` says so. `data_quality` also reports missing resource data.
    """
    return _cached(("pipeline", date, tech), lambda: _wrap(a, *a.pipeline(tech, date)))


@router.get("/summary", summary="Catalonia at a glance", responses=ex.ok(ex.SUMMARY))
def summary(date: date = Query(...), a: Analytics = Depends(get_analytics)) -> dict:
    """Best opportunity and most saturated county for each technology, plus the total installed power in Catalonia.

    `best_opportunity` is the county with the highest `opportunity` (see opportunity-ranking) and `most_saturated` the one with the highest `saturation`. `installed_kw_total` is the power in service. `data_quality` reports what is missing for each technology.
    """
    return _cached(("summary", date), lambda: _wrap(a, *a.summary(date)))


@router.get("/zones/{zone}/potential-vs-installed", summary="Resource versus installed capacity of a county", responses=ex.ok(ex.POTENTIAL))
def potential_vs_installed(zone: str, date: date = Query(...), tech: Tech = Query(...),
                           a: Analytics = Depends(get_analytics)) -> dict:
    """Compares the resource of one county with what is installed in it.

    `resource_index` (0 to 1) comes from Open-Meteo; `installed_kw`, `area_km2` and `kw_per_km2` from the Generalitat data and a fixed table of county areas; `saturation` (0 to 1) is `kw_per_km2` relative to the busiest counties. `zone` is the county code, for example `segria`. An unknown county returns 404. `data_quality` explains missing data.
    """
    def compute():
        _zone(a, zone)
        return _wrap(a, *a.potential_vs_installed(zone, tech, date))
    return _cached(("potential", zone, date, tech), compute)


@router.get("/zones/{zone}/timeseries", summary="Resource index of a county over time", responses=ex.ok(ex.TIMESERIES))
def timeseries(zone: str, date_from: date = Query(..., alias="from"), date_to: date = Query(..., alias="to"),
               tech: Tech = Query(...), a: Analytics = Depends(get_analytics)) -> dict:
    """Daily resource `index` (0 to 1) of one county between `from` and `to` (at most 400 days), from Open-Meteo.

    Days without data are not returned, and `data_quality.missing` counts them. `from` after `to`, or a range over 400 days, returns 422.
    """
    if date_from > date_to:
        raise HTTPException(422, "'from' must not be after 'to'")
    if (date_to - date_from).days > MAX_RANGE_DAYS:
        raise HTTPException(422, f"The range cannot exceed {MAX_RANGE_DAYS} days")
    def compute():
        _zone(a, zone)
        return _wrap(a, *a.timeseries(zone, tech, date_from, date_to))
    return _cached(("timeseries", zone, date_from, date_to, tech), compute)
