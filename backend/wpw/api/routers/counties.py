"""Reference list of counties."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from wpw.api.deps import CurrentUser, current_user, get_db
from wpw.api.errors import error_responses
from wpw.api.examples import ok
from wpw.core.models import County

router = APIRouter(prefix="/counties", tags=["counties"])


@router.get("", responses={**ok("counties"), **error_responses(401)}, summary="The 43 counties of Catalonia")
def list_counties(db: Session = Depends(get_db), _: CurrentUser = Depends(current_user)):
    return {"items": [{"code": c.code, "name": c.name, "capital": c.capital, "area_km2": c.area_km2,
                       "lat": c.lat, "lon": c.lon}
                      for c in db.scalars(select(County).order_by(County.name))]}
