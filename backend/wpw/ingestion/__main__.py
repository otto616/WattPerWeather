"""Entry point of the ingestion service: ``python -m wpw.ingestion``.

Starts the gRPC server and the background scheduler that runs every ETL
periodically (asynchronously, never blocking the API).
"""

from __future__ import annotations

import logging
import signal
import threading
import uuid
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from wpw.core.config import get_settings
from wpw.core.counties import seed_counties
from wpw.core.db import create_schema, init_engine, session_scope
from wpw.core.logging import configure_logging
from wpw.ingestion.etl.icaen import IcaenEtl
from wpw.ingestion.etl.openmeteo import OpenMeteoEtl
from wpw.ingestion.grpc_server import build_server
from wpw.ingestion.http_client import CircuitBreaker, ResilientClient
from wpw.ingestion.runner import AlreadyRunningError, RunManager

logger = logging.getLogger("wpw.ingestion")


def main() -> None:
    settings = get_settings()
    settings.require_real_secrets("internal_grpc_token")  # this service has no JWT secret
    configure_logging("ingestion", settings.log_level)
    init_engine(settings.database_url, pool_size=5, max_overflow=5)
    create_schema()
    with session_scope() as session:
        seed_counties(session)

    def client(source: str, min_interval: float, headers: dict | None = None) -> ResilientClient:
        return ResilientClient(
            source,
            timeout=settings.http_timeout_seconds,
            max_attempts=settings.http_max_attempts,
            backoff_base=settings.http_backoff_base_seconds,
            backoff_max=settings.http_backoff_max_seconds,
            min_interval=min_interval,
            breaker=CircuitBreaker(settings.circuit_failure_threshold, settings.circuit_cooldown_seconds),
            headers=headers,
        )

    # One long-lived client (and circuit breaker) per source.
    clients = {
        "openmeteo": client("openmeteo", settings.openmeteo_min_interval_seconds),
        "icaen": client("icaen", settings.icaen_min_interval_seconds,
                        {"X-App-Token": settings.socrata_app_token} if settings.socrata_app_token else None),
    }
    manager = RunManager({
        "openmeteo": lambda: OpenMeteoEtl(clients["openmeteo"], history_days=settings.openmeteo_history_days,
                                          forecast_days=settings.openmeteo_forecast_days),
        "icaen": lambda: IcaenEtl(clients["icaen"]),
    })
    interrupted = manager.recover_interrupted_runs()
    if interrupted:
        logger.warning("closed runs interrupted by a restart", extra={"runs": interrupted})

    scheduler = BackgroundScheduler(timezone="UTC")
    intervals = {"openmeteo": settings.openmeteo_schedule_hours, "icaen": settings.icaen_schedule_hours}

    def scheduled_run(source: str) -> None:
        try:
            manager.start_run(source, f"schedule-{source}-{uuid.uuid4()}", trigger="schedule")
        except AlreadyRunningError:
            logger.info("scheduled run skipped: already running", extra={"source": source})

    if settings.scheduler_enabled:
        first = datetime.now(timezone.utc) + timedelta(seconds=10)
        for index, (source, hours) in enumerate(intervals.items()):
            scheduler.add_job(
                scheduled_run, "interval", hours=hours, args=[source], id=f"etl-{source}",
                next_run_time=first + timedelta(seconds=30 * index) if settings.run_on_startup else None,
                max_instances=1, coalesce=True)
        scheduler.start()

    def status_provider() -> list[dict]:
        result = []
        for source, http in clients.items():
            job = scheduler.get_job(f"etl-{source}") if settings.scheduler_enabled else None
            result.append({
                "source": source,
                "circuit_state": http.breaker.state,
                "consecutive_failures": http.breaker.consecutive_failures,
                "open_until": http.breaker.open_until(),
                "running": manager.is_running(source),
                "next_scheduled_run": job.next_run_time.isoformat() if job and job.next_run_time else "",
            })
        return result

    server = build_server(manager, status_provider, settings.internal_grpc_token, settings.ingestion_grpc_port)
    server.start()
    logger.info("ingestion service listening", extra={"port": settings.ingestion_grpc_port})

    stop = threading.Event()
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, lambda *_: stop.set())
    stop.wait()
    logger.info("shutting down")
    if settings.scheduler_enabled:
        scheduler.shutdown(wait=False)
    server.stop(grace=5).wait()
    manager.shutdown()


if __name__ == "__main__":
    main()
