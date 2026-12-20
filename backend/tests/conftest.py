"""Shared fixtures: database, app with a fake ingestion service.

The suite runs on in-memory SQLite by default. Set TEST_DATABASE_URL to a PostgreSQL URL to run
the same tests against the real engine (the CI does both); every test starts from empty tables.
"""

from __future__ import annotations

import os

os.environ.setdefault("BCRYPT_ROUNDS", "4")  # fast hashing in tests only

import pytest
from fastapi.testclient import TestClient

from wpw.api.deps import rate_limiter
from wpw.api.errors import ApiError
from wpw.api.main import create_app
from wpw.api.services.cache import analytics_cache
from wpw.core import db as core_db
from wpw.core.config import Settings, get_settings
from wpw.core.counties import seed_counties
from wpw.core.models import User


class FakeIngestion:
    """Stands in for the gRPC ingestion service."""

    def __init__(self):
        self.available = True
        self.runs: dict[str, dict] = {}
        self.keys: dict[str, str] = {}

    def _check(self):
        if not self.available:
            raise ApiError(503, "Ingestion service unavailable; stored data is still served")

    def start_run(self, source, request_key, requested_by):
        self._check()
        if request_key and request_key in self.keys:
            return {**self.runs[self.keys[request_key]], "reused": True}
        run_id = f"run-{len(self.runs) + 1}"
        run = {"run_id": run_id, "source": source, "status": "queued", "fetched": 0, "stored": 0,
               "error": None, "started_at": None, "finished_at": None, "trigger": "manual", "reused": False}
        self.runs[run_id] = run
        if request_key:
            self.keys[request_key] = run_id
        return run

    def get_run(self, run_id):
        self._check()
        if run_id not in self.runs:
            raise ApiError(404, f"run {run_id} not found")
        return self.runs[run_id]

    def get_latest_run(self, source):
        self._check()
        raise ApiError(404, "never ran")

    def status(self, timeout=1.0):
        self._check()
        return {"status": "ok", "version": "test",
                "sources": {s: {"circuit_state": "closed", "consecutive_failures": 0, "open_until": None,
                                "running": False, "next_scheduled_run": None} for s in ("openmeteo", "icaen")}}

    def watch_run(self, run_id, timeout=900.0):
        yield {"run_id": run_id, "finished": True}

    def close(self):
        pass


@pytest.fixture()
def settings() -> Settings:
    return Settings(environment="test", database_url=os.getenv("TEST_DATABASE_URL", "sqlite://"), jwt_secret="test-secret-test-secret",
                    internal_grpc_token="test-internal-token", cors_origins=["http://localhost:8080"],
                    login_rate_limit_per_minute=1000, user_rate_limit_per_minute=10000)


@pytest.fixture()
def database(settings):
    engine = core_db.init_engine(settings.database_url)
    core_db.Base.metadata.drop_all(engine)  # a PostgreSQL test database may keep rows from an aborted run
    core_db.create_schema()
    with core_db.session_scope() as session:
        seed_counties(session)
    yield engine
    core_db.Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def ingestion() -> FakeIngestion:
    return FakeIngestion()


@pytest.fixture()
def client(settings, database, ingestion):
    rate_limiter.reset()
    analytics_cache.clear()
    app = create_app(settings, init_database=False, ingestion_client=ingestion)
    app.dependency_overrides[get_settings] = lambda: settings
    with TestClient(app) as test_client:
        yield test_client


def register_and_login(client, email="user@example.com", password="Password123", role=None) -> dict:
    """Create a user (promoting it directly in the DB if role=admin) and log in."""
    response = client.post("/auth/register", json={"email": email, "password": password, "full_name": "Test"})
    assert response.status_code == 201, response.text
    if role == "admin":
        with core_db.session_scope() as session:
            session.get(User, response.json()["id"]).role = "admin"
    tokens = client.post("/auth/login", json={"email": email, "password": password}).json()
    return {**tokens, "headers": {"Authorization": f"Bearer {tokens['access_token']}"}}


@pytest.fixture()
def user(client):
    return register_and_login(client)


@pytest.fixture()
def admin(client):
    return register_and_login(client, "admin@example.com", "AdminPass123", role="admin")
