import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.db.models import EtlRun
from app.db.session import get_session, get_session_factory
from app.etl import runner
from app.etl.result import EtlResult
from app.main import app


@pytest.fixture
def api(session, monkeypatch):
    factory = sessionmaker(bind=session.get_bind(), expire_on_commit=False)
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_session_factory] = lambda: factory
    monkeypatch.setitem(runner.SOURCES, "openmeteo", lambda s, c: EtlResult(fetched=3, stored=3))
    monkeypatch.setitem(runner.SOURCES, "generalitat", lambda s, c: EtlResult(fetched=1, stored=1))
    yield TestClient(app)  # sense "with": no s'executa el lifespan (ni la BD real)
    app.dependency_overrides.clear()


def test_post_run_returns_202_with_run_id_and_it_finishes(api):
    r = api.post("/etl/openmeteo/run")
    assert r.status_code == 202
    run_id = r.json()["run_id"]
    results = api.get("/etl/openmeteo/results")
    assert results.status_code == 200
    body = results.json()
    assert body["id"] == run_id and body["status"] == "success" and body["stored"] == 3


def test_same_request_key_returns_the_same_run(api, session):
    a = api.post("/etl/openmeteo/run", params={"request_key": "abc"}).json()["run_id"]
    b = api.post("/etl/openmeteo/run", params={"request_key": "abc"}).json()["run_id"]
    assert a == b
    assert session.query(EtlRun).count() == 1


def test_unknown_source_is_404(api):
    assert api.post("/etl/nope/run").status_code == 404
    assert api.get("/etl/nope/results").status_code == 404
    assert api.get("/etl/nope/history").status_code == 404


def test_results_is_404_when_there_are_no_runs_yet(api):
    assert api.get("/etl/generalitat/results").status_code == 404


def test_history_is_paginated_newest_first(api):
    ids = [api.post("/etl/openmeteo/run").json()["run_id"] for _ in range(5)]
    page = api.get("/etl/openmeteo/history", params={"page": 2, "limit": 2}).json()
    assert page["total"] == 5 and page["page"] == 2 and page["limit"] == 2
    assert [r["id"] for r in page["items"]] == [ids[2], ids[1]]


def test_history_rejects_bad_pagination(api):
    assert api.get("/etl/openmeteo/history", params={"limit": 0}).status_code == 422
    assert api.get("/etl/openmeteo/history", params={"page": 0}).status_code == 422
