from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import EtlRun
from app.db.session import get_session, get_session_factory
from app.deps import require_admin
from app.etl import runner
from app.routers import examples as ex

router = APIRouter(prefix="/etl", tags=["etl"], dependencies=[Depends(require_admin)])


def _check_source(source: str) -> None:
    if source not in runner.SOURCES:
        raise HTTPException(404, f"Unknown source '{source}'. Use one of: {', '.join(runner.SOURCES)}")


def _out(run: EtlRun) -> dict:
    return {
        "id": run.id, "source": run.source, "status": run.status,
        "started_at": run.started_at, "finished_at": run.finished_at,
        "fetched": run.fetched, "stored": run.stored, "error": run.error,
    }


@router.post("/{source}/run", status_code=202, summary="Start an ETL run", responses=ex.ok(ex.RUN_STARTED, "Run accepted", 202))
def run_etl(
    source: str,
    background: BackgroundTasks,
    request_key: str | None = Query(None, max_length=128, description="Idempotency key: repeating it returns the same run."),
    session: Session = Depends(get_session),
    factory: sessionmaker = Depends(get_session_factory),
) -> dict:
    """Starts an ETL run in the background and answers immediately with 202 and the run identifier.

    `source` is `openmeteo` (weather and river discharge) or `generalitat` (installed capacity and projects). Repeating a call with the same `request_key` returns the same run instead of starting another one. Follow the result with GET /etl/{source}/results. Unknown source: 404. Admin only.
    """
    _check_source(source)
    run, created = runner.get_or_create_run(session, source, request_key)
    if created:
        background.add_task(runner.execute_run, run.id, source, factory)
    return {"run_id": run.id, "source": source, "status": run.status}


@router.get("/{source}/results", summary="Result of the latest run", responses=ex.ok(ex.RUN))
def last_result(source: str, session: Session = Depends(get_session)) -> dict:
    """Result of the most recent run of this source: `status` (running, success or failed), `fetched` and `stored` records, and `error` with the problems found, if any. A run with `success` and an `error` text finished but skipped some data. 404 if the source has never run. Admin only."""
    _check_source(source)
    run = session.query(EtlRun).filter_by(source=source).order_by(EtlRun.id.desc()).first()
    if run is None:
        raise HTTPException(404, f"No runs yet for '{source}'")
    return _out(run)


@router.get("/{source}/history", summary="Paginated log of runs", responses=ex.ok(ex.HISTORY))
def history(
    source: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> dict:
    """Paginated log of all runs of this source, newest first, with `page`, `limit` (1 to 100) and the `total` number of runs. Admin only."""
    _check_source(source)
    query = session.query(EtlRun).filter_by(source=source)
    total = query.count()
    runs = query.order_by(EtlRun.id.desc()).offset((page - 1) * limit).limit(limit).all()
    return {"items": [_out(r) for r in runs], "page": page, "limit": limit, "total": total}
