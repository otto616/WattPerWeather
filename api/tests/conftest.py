import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import init_db


@pytest.fixture
def session():
    """Base de dades SQLite en memòria, amb comarques i punts de riu carregats."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    with sessionmaker(bind=engine, expire_on_commit=False)() as s:
        init_db(s)
        yield s


@pytest.fixture(autouse=True)
def _clean_analytics_cache():
    """Cada prova comença amb la memòria cau buida (si no, es contaminarien entre elles)."""
    from app.analytics.cache import cache
    cache.clear()
    yield
    cache.clear()
