"""Planificació dels ETL en segon pla (només arrenca si SCHEDULER_ENABLED=true)."""
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.db.session import get_sessionmaker
from app.etl.runner import execute_run, get_or_create_run

log = logging.getLogger("wpw.etl.scheduler")


def _scheduled(source: str) -> None:
    factory = get_sessionmaker()
    with factory() as session:
        run, _ = get_or_create_run(session, source, None)
    log.info("scheduled etl %s -> run %s", source, run.id)
    execute_run(run.id, source, factory)


def build_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(_scheduled, "cron", args=["openmeteo"], hour=3, id="etl-openmeteo",
                      misfire_grace_time=3600)
    scheduler.add_job(_scheduled, "cron", args=["generalitat"], day_of_week="mon", hour=4,
                      id="etl-generalitat", misfire_grace_time=3600)
    return scheduler
