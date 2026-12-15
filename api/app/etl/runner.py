"""Executa un ETL i en deixa constància a `etl_runs` (inici, final, registres, errors)."""
import logging
import time
from collections.abc import Callable
from datetime import datetime, timezone

import httpx
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.analytics.cache import cache
from app.db.models import EtlRun
from app.etl.generalitat import run_generalitat
from app.etl.openmeteo import run_openmeteo
from app.etl.result import EtlResult

log = logging.getLogger("wpw.etl.runner")


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


SOURCES: dict[str, Callable[[Session, httpx.Client], EtlResult]] = {
    "openmeteo": lambda s, c: run_openmeteo(s, c, sleep=_sleep),
    "generalitat": lambda s, c: run_generalitat(s, c, sleep=_sleep),
}


class UnknownSource(Exception):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_or_create_run(session: Session, source: str, request_key: str | None) -> tuple[EtlRun, bool]:
    """Torna (execució, és_nova). La mateixa `request_key` sempre dona la mateixa execució."""
    if source not in SOURCES:
        raise UnknownSource(source)
    if request_key:
        existing = session.query(EtlRun).filter_by(request_key=request_key).first()
        if existing:
            return existing, False
    run = EtlRun(source=source, request_key=request_key, started_at=_now(), status="running")
    session.add(run)
    try:
        session.commit()
    except IntegrityError:  # una altra petició amb la mateixa clau ha guanyat la cursa
        session.rollback()
        return session.query(EtlRun).filter_by(request_key=request_key).one(), False
    return run, True


def fail_interrupted_runs(session: Session) -> int:
    """En arrencar l'API, cap ETL pot estar encara en marxa: els que ho semblen es van interrompre."""
    runs = session.query(EtlRun).filter_by(status="running").all()
    for run in runs:
        run.status = "failed"
        run.error = "interrupted: the API restarted while this run was in progress"
        run.finished_at = _now()
    session.commit()
    return len(runs)


def start_run(session: Session, source: str, request_key: str | None) -> EtlRun:
    return get_or_create_run(session, source, request_key)[0]


def execute_run(run_id: int, source: str, session_factory: sessionmaker) -> None:
    """Fa l'ETL i desa el resultat. Mai propaga errors: una fallada d'ETL no ha de tombar l'API."""
    with session_factory() as session:
        run = session.get(EtlRun, run_id)
        try:
            with httpx.Client() as client:
                result = SOURCES[source](session, client)
            run.status = "success"
            run.fetched, run.stored = result.fetched, result.stored
            run.error = "; ".join(result.errors)[:2000] or None
            cache.clear()  # les dades han canviat: els resultats guardats ja no valen
        except Exception as exc:  # noqa: BLE001 - cal capturar-ho tot i registrar-ho
            session.rollback()
            run = session.get(EtlRun, run_id)
            run.status = "failed"
            run.error = f"{type(exc).__name__}: {exc}"[:2000]
            log.error("etl %s run %s failed: %s", source, run_id, exc)
        run.finished_at = _now()
        session.commit()
