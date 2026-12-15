from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import get_settings
from app.db.session import get_sessionmaker, init_db
from app.etl.runner import fail_interrupted_runs
from app.etl.scheduler import build_scheduler
from app.routers import analytics, etl


@asynccontextmanager
async def lifespan(_: FastAPI):
    with get_sessionmaker()() as session:
        init_db(session)
        fail_interrupted_runs(session)
    scheduler = build_scheduler() if get_settings().scheduler_enabled else None
    if scheduler:
        scheduler.start()
    yield
    if scheduler:
        scheduler.shutdown(wait=False)


app = FastAPI(title="WattPerWeather API", lifespan=lifespan)
app.include_router(etl.router)
app.include_router(analytics.router)
