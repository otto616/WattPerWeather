"""GET /health: database, ingestion service and every external source (N1)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from wpw.api.deps import get_db
from wpw.api.errors import ApiError
from wpw.api.examples import ok
from wpw.api.services.analytics import source_freshness
from wpw.core.config import Settings, get_settings
from wpw.core.db import ping

router = APIRouter(tags=["health"])


@router.get("/health", responses=ok("health"), summary="Status of the database, the ingestion service and each external source")
def health(request: Request, settings: Settings = Depends(get_settings), db: Session = Depends(get_db)):
    """``status``: ``ok`` (everything fine), ``degraded`` (the API answers with
    stored data, but the ingestion service or a source has a problem) or
    ``down`` (the database is unreachable; HTTP 503)."""
    report: dict = {"status": "ok", "database": {}, "ingestion_service": {}, "sources": {}}

    try:
        report["database"] = {"status": "up", "latency_ms": ping(db)}
        freshness = source_freshness(db, settings)
    except Exception as exc:
        report["database"] = {"status": "down", "error": type(exc).__name__}
        freshness = {}

    try:
        ingestion = request.app.state.ingestion.status(timeout=1.0)
        report["ingestion_service"] = {"status": "up", "version": ingestion["version"]}
        circuits = ingestion["sources"]
    except ApiError as exc:
        report["ingestion_service"] = {"status": "unavailable", "error": exc.message}
        circuits = {}

    for source in ("openmeteo", "icaen"):
        info = dict(freshness.get(source, {}))
        circuit = circuits.get(source)
        info["circuit_state"] = circuit["circuit_state"] if circuit else "unknown"
        info["running"] = circuit["running"] if circuit else None
        info["next_scheduled_run"] = circuit["next_scheduled_run"] if circuit else None
        if not info.get("last_successful_run"):
            status = "never_ran"
        elif info.get("stale"):
            status = "stale"  # old data is still served, with its age
        else:
            status = "ok"
        if circuit and circuit["circuit_state"] != "closed":
            status = "failing"  # circuit breaker open: the source is not being called
        info["status"] = status
        report["sources"][source] = info

    if report["database"]["status"] != "up":
        report["status"] = "down"
    elif report["ingestion_service"]["status"] != "up" or any(
            s["status"] != "ok" for s in report["sources"].values()):
        report["status"] = "degraded"
    return JSONResponse(report, status_code=503 if report["status"] == "down" else 200)
