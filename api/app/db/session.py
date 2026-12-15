from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.data.zones import RIVER_POINTS, ZONES
from app.db.models import Base, RiverPoint, Zone


@lru_cache
def get_engine():
    url = get_settings().database_url
    kwargs = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {}
    return create_engine(url, pool_pre_ping=True, **kwargs)


def get_sessionmaker() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), expire_on_commit=False)


def get_session() -> Iterator[Session]:
    session = get_sessionmaker()()
    try:
        yield session
    finally:
        session.close()


def init_db(session: Session) -> None:
    """Crea les taules i carrega les comarques i els punts de riu (idempotent)."""
    Base.metadata.create_all(session.get_bind())
    existing = {code for (code,) in session.query(Zone.code)}
    session.add_all(
        Zone(code=z.code, name=z.name, lat=z.lat, lon=z.lon, area_km2=z.area_km2)
        for z in ZONES if z.code not in existing
    )
    session.flush()
    if session.query(RiverPoint).count() == 0:
        session.add_all(RiverPoint(zone_code=p.zone_code, name=p.name, lat=p.lat, lon=p.lon) for p in RIVER_POINTS)
    session.commit()


def get_session_factory() -> sessionmaker[Session]:
    """Dependència que dóna la factoria de sessions (els treballs en segon pla en necessiten una pròpia)."""
    return get_sessionmaker()
