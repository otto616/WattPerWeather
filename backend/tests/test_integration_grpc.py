"""Integration level: the REST API talks to a real gRPC ingestion server (real RunManager,
real channel, real auth interceptor) instead of the FakeIngestion used by the other tests.

The ETL is a small stand-in that writes rows with the same upsert as the real ETLs, so the
idempotency of the whole chain REST -> gRPC -> run manager -> database is checked too.
"""

from __future__ import annotations

import json
import socket
import time
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from wpw.api.deps import rate_limiter
from wpw.api.grpc_client import IngestionClient
from wpw.api.main import create_app
from wpw.api.services.cache import analytics_cache
from wpw.core.config import get_settings
from wpw.core.db import session_scope, upsert
from wpw.core.models import EtlRun, WeatherDaily
from wpw.ingestion.grpc_server import build_server
from wpw.ingestion.runner import RunManager

from tests.conftest import register_and_login


class TwoRowEtl:
    """Writes the same two weather rows every time it runs (like an ETL re-fetching a day)."""

    def run(self, ctx):
        rows = [{"county_code": code, "date": date(2026, 1, 1), "radiation_mj_m2": 10.0, "is_forecast": False}
                for code in ("01", "02")]
        ctx.progress("fetched", fetched=len(rows))
        with session_scope() as session:
            stored = upsert(session, WeatherDaily, rows, ["county_code", "date"])
        ctx.progress("stored", stored=stored)


@pytest.fixture()
def settings(settings, tmp_path):
    """The API thread and the ETL worker write at the same time here. In-memory SQLite shares a
    single connection between threads, which can lose a commit, so use a file (or PostgreSQL)."""
    if settings.database_url == "sqlite://":
        return settings.model_copy(update={"database_url": f"sqlite:///{tmp_path / 'integration.db'}"})
    return settings


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture()
def grpc_stack(settings, database):
    port = free_port()
    manager = RunManager({"icaen": TwoRowEtl, "openmeteo": TwoRowEtl}, max_workers=1)
    status = lambda: [{"source": s, "circuit_state": "closed", "consecutive_failures": 0, "open_until": "",
                       "running": manager.is_running(s), "next_scheduled_run": ""} for s in ("openmeteo", "icaen")]
    server = build_server(manager, status, settings.internal_grpc_token, port)
    server.start()
    api_settings = settings.model_copy(update={"ingestion_grpc_target": f"127.0.0.1:{port}"})
    rate_limiter.reset()
    analytics_cache.clear()
    app = create_app(api_settings, init_database=False, ingestion_client=IngestionClient(api_settings))
    app.dependency_overrides[get_settings] = lambda: api_settings
    with TestClient(app) as client:
        yield client, server, api_settings
    server.stop(0)
    manager.shutdown()


def wait_finished(client, headers, run_id) -> dict:
    for _ in range(100):
        run = client.get(f"/etl/runs/{run_id}", headers=headers).json()
        if run["status"] in ("succeeded", "partial", "failed"):
            return run
        time.sleep(0.05)
    raise AssertionError(f"run {run_id} did not finish: {run}")


def test_rest_run_goes_through_grpc_and_is_idempotent_end_to_end(grpc_stack):
    client, _, _ = grpc_stack
    admin = register_and_login(client, "admin@example.com", "AdminPass123", role="admin")
    headers = {**admin["headers"], "Idempotency-Key": "demo-key-1"}

    first = client.post("/etl/icaen/run", headers=headers)
    assert first.status_code == 202 and first.headers["Location"] == f"/etl/runs/{first.json()['run_id']}"
    again = client.post("/etl/icaen/run", headers=headers)          # same key -> same run, no second run
    assert again.json()["run_id"] == first.json()["run_id"] and again.json()["reused"] is True

    run = wait_finished(client, admin["headers"], first.json()["run_id"])
    assert run["status"] == "succeeded" and run["served_from"] == "ingestion_service"

    # a second run with a new key re-writes the same rows: the upsert updates, never duplicates
    second = client.post("/etl/icaen/run", headers={**admin["headers"], "Idempotency-Key": "demo-key-2"})
    wait_finished(client, admin["headers"], second.json()["run_id"])
    with session_scope() as session:
        assert session.scalar(select(func.count()).select_from(WeatherDaily)) == 2
        assert session.scalar(select(func.count()).select_from(EtlRun)) == 2

    via_grpc = client.get("/etl/icaen/results", headers=admin["headers"]).json()
    via_db = client.get("/etl/icaen/results?transport=db", headers=admin["headers"]).json()
    assert via_grpc["run_id"] == via_db["run_id"] == second.json()["run_id"]
    assert (via_grpc["served_from"], via_db["served_from"]) == ("ingestion_service", "database")


def test_sse_relays_the_watchrun_stream(grpc_stack):
    client, _, _ = grpc_stack
    admin = register_and_login(client, "admin@example.com", "AdminPass123", role="admin")
    run_id = client.post("/etl/openmeteo/run", headers=admin["headers"]).json()["run_id"]
    with client.stream("GET", f"/etl/runs/{run_id}/events", headers=admin["headers"]) as response:
        assert response.headers["content-type"].startswith("text/event-stream")
        events = [json.loads(line[len("data: "):]) for line in response.iter_lines() if line.startswith("data: ")]
    assert events[-1]["finished"] is True and events[-1]["stored"] == 2


def test_wrong_internal_token_is_refused_by_the_ingestion_service(grpc_stack):
    client, _, api_settings = grpc_stack
    intruder = IngestionClient(api_settings.model_copy(update={"internal_grpc_token": "not-the-shared-secret"}))
    with pytest.raises(Exception) as caught:
        intruder.start_run("icaen", "x", None)
    assert getattr(caught.value, "status", None) == 502      # UNAUTHENTICATED, mapped in one place
    intruder.close()


def test_ingestion_down_gives_503_and_reads_fall_back_to_the_database(grpc_stack):
    client, server, _ = grpc_stack
    admin = register_and_login(client, "admin@example.com", "AdminPass123", role="admin")
    run_id = client.post("/etl/icaen/run", headers=admin["headers"]).json()["run_id"]
    wait_finished(client, admin["headers"], run_id)

    server.stop(0).wait()                                     # the ingestion service goes away
    started = client.post("/etl/icaen/run", headers=admin["headers"])
    assert started.status_code == 503 and started.json()["error"]["request_id"]
    result = client.get("/etl/icaen/results", headers=admin["headers"])
    assert result.status_code == 200 and result.json()["served_from"] == "database"
    health = client.get("/health").json()
    assert health["status"] == "degraded" and health["ingestion_service"]["status"] != "up"
