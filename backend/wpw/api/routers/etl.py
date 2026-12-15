"""Manual ETL control (A3), backed by the ingestion service over gRPC (Module E).

Starting and watching runs needs the ingestion service. Results and history
are also stored in the shared database, so they keep working when the
ingestion service is down (graceful degradation).
"""

from __future__ import annotations

import json
import math
from typing import Literal

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from wpw.api.deps import CurrentUser, get_db, require_admin
from wpw.api.errors import ApiError, error_responses
from wpw.api.examples import ok
from wpw.api.grpc_client import IngestionClient
from wpw.core.db import iso
from wpw.core.models import EtlRun

router = APIRouter(prefix="/etl", tags=["etl"])

Source = Literal["openmeteo", "icaen"]


def ingestion(request: Request) -> IngestionClient:
    return request.app.state.ingestion


def run_from_db(run: EtlRun) -> dict:
    return {"run_id": run.id, "source": run.source, "status": run.status, "fetched": run.fetched,
            "stored": run.stored, "errors": run.errors, "error": run.error_message,
            "started_at": iso(run.started_at), "finished_at": iso(run.finished_at),
            "trigger": run.trigger, "requested_by": run.requested_by, "created_at": iso(run.created_at),
            "details": run.details}


@router.post("/{source}/run", status_code=202, responses={**ok("etl_run_started", 202), **error_responses(400, 401, 403, 409, 503, 504)},
             summary="Start a run of the ETL of a source (returns 202 with the run id)")
def start_run(
    source: Source,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key", max_length=100,
                                         description="Repeat the same key to get the same run back"),
    client: IngestionClient = Depends(ingestion),
    admin: CurrentUser = Depends(require_admin),
):
    """The run happens in the ingestion service, in the background. Follow it
    with ``GET /etl/runs/{run_id}`` or the live stream
    ``GET /etl/runs/{run_id}/events``. 409 if a run of the source is already in progress."""
    run = client.start_run(source, idempotency_key, admin.id)
    return JSONResponse(run, status_code=202, headers={"Location": f"/etl/runs/{run['run_id']}"})


@router.get("/{source}/results", responses={**ok("etl_run"), **error_responses(400, 401, 403, 404)},
            summary="Result of the last run of a source")
def last_result(
    source: Source,
    transport: Literal["grpc", "db"] = Query("grpc", description="grpc (default, falls back to db) or db directly"),
    db: Session = Depends(get_db),
    client: IngestionClient = Depends(ingestion),
    _: CurrentUser = Depends(require_admin),
):
    if transport == "grpc":
        try:
            return {**client.get_latest_run(source), "served_from": "ingestion_service"}
        except ApiError as exc:
            if exc.status not in (503, 504):
                raise
    run = db.scalar(select(EtlRun).where(EtlRun.source == source).order_by(EtlRun.created_at.desc()).limit(1))
    if run is None:
        raise ApiError(404, f"Source {source} has never run")
    return {**run_from_db(run), "served_from": "database"}


@router.get("/{source}/history", responses={**ok("etl_history"), **error_responses(400, 401, 403)},
            summary="Paginated log of all runs of a source")
def history(
    source: Source,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: Literal["queued", "running", "succeeded", "partial", "failed"] | None = None,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    query = select(EtlRun).where(EtlRun.source == source)
    if status:
        query = query.where(EtlRun.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    runs = db.scalars(query.order_by(EtlRun.created_at.desc()).offset((page - 1) * limit).limit(limit)).all()
    return {"items": [run_from_db(r) for r in runs],
            "pagination": {"page": page, "limit": limit, "total": total, "pages": math.ceil(total / limit)}}


@router.get("/runs/{run_id}", responses={**ok("etl_run"), **error_responses(401, 403, 404)},
            summary="State of one run")
def get_run(run_id: str, db: Session = Depends(get_db), client: IngestionClient = Depends(ingestion),
            _: CurrentUser = Depends(require_admin)):
    try:
        return {**client.get_run(run_id), "served_from": "ingestion_service"}
    except ApiError as exc:
        if exc.status not in (503, 504):
            raise
    run = db.get(EtlRun, run_id)
    if run is None:
        raise ApiError(404, f"Run {run_id} not found")
    return {**run_from_db(run), "served_from": "database"}


@router.get("/runs/{run_id}/events", response_class=StreamingResponse, responses={**ok("etl_events", media_type="text/event-stream"), **error_responses(401, 403, 404, 503)},
            summary="Live progress of a run (Server-Sent Events relayed from gRPC WatchRun)")
def run_events(run_id: str, client: IngestionClient = Depends(ingestion), _: CurrentUser = Depends(require_admin)):
    """``text/event-stream``; each ``data:`` line is a JSON RunEvent. The stream
    ends after the event with ``finished: true``."""
    client.get_run(run_id)  # fail fast with a proper status (404 / 503) before streaming

    def stream():
        try:
            for event in client.watch_run(run_id):
                yield f"data: {json.dumps(event)}\n\n"
        except ApiError as exc:
            yield f"event: error\ndata: {json.dumps({'status': exc.status, 'message': exc.message})}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
