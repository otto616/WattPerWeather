"""The current user's own resources: followed counties with optional alerts."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from wpw.api.deps import CurrentUser, current_user, get_db
from wpw.api.errors import ApiError, error_responses
from wpw.api.examples import ok
from wpw.api.routers.analytics import cached_scores
from wpw.api.schemas import FavoriteIn
from wpw.api.services.analytics import default_period
from wpw.core.models import County, FavoriteCounty

router = APIRouter(prefix="/me", tags=["me"])


def _favorite_out(fav: FavoriteCounty, county: County, row: dict | None) -> dict:
    value = None
    if row and fav.alert_metric:
        value = row["opportunity"][fav.alert_metric.removeprefix("opportunity_")]
    return {"county_code": fav.county_code, "county_name": county.name, "note": fav.note,
            "alert_metric": fav.alert_metric, "alert_threshold": fav.alert_threshold,
            "current_value": value,
            "alert_triggered": (value is not None and fav.alert_threshold is not None and value >= fav.alert_threshold),
            "opportunity": row["opportunity"] if row else None}


@router.get("/favorites", responses={**ok("favorites"), **error_responses(401)}, summary="Counties I follow, with alert status")
def list_favorites(db: Session = Depends(get_db), user: CurrentUser = Depends(current_user)):
    """``alert_triggered`` is true when the chosen opportunity score of the county
    (last 365 days) is at or above the threshold the user set."""
    favorites = db.execute(select(FavoriteCounty, County).join(County).where(FavoriteCounty.user_id == user.id)
                           .order_by(County.name)).all()
    rows = {r["code"]: r for r in cached_scores(db, default_period())[0]} if favorites else {}
    return {"items": [_favorite_out(f, c, rows.get(c.code)) for f, c in favorites]}


@router.put("/favorites/{county_code}", responses={**ok("favorite"), **error_responses(400, 401, 404)},
            summary="Follow a county (or update the note / alert)")
def put_favorite(county_code: str, body: FavoriteIn, db: Session = Depends(get_db),
                 user: CurrentUser = Depends(current_user)):
    if body.county_code and body.county_code != county_code:
        raise ApiError(400, "county_code in the path and the body differ")
    county = db.get(County, county_code)
    if county is None:
        raise ApiError(404, f"County {county_code} not found")
    fav = db.get(FavoriteCounty, (user.id, county_code)) or FavoriteCounty(user_id=user.id, county_code=county_code)
    fav.note, fav.alert_metric, fav.alert_threshold = body.note, body.alert_metric, body.alert_threshold
    db.add(fav)
    db.commit()
    row = next((r for r in cached_scores(db, default_period())[0] if r["code"] == county_code), None)
    return _favorite_out(fav, county, row)


@router.delete("/favorites/{county_code}", status_code=204, responses=error_responses(401, 404),
               summary="Stop following a county")
def delete_favorite(county_code: str, db: Session = Depends(get_db), user: CurrentUser = Depends(current_user)):
    fav = db.get(FavoriteCounty, (user.id, county_code))
    if fav is None:
        raise ApiError(404, f"You do not follow county {county_code}")
    db.delete(fav)
    db.commit()
    return Response(status_code=204)
