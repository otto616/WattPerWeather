from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.session import get_sessionmaker, init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    with get_sessionmaker()() as session:
        init_db(session)
    yield


app = FastAPI(title="WattPerWeather API", lifespan=lifespan)
