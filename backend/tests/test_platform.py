"""ETL endpoints, graceful degradation, health, favourites and observability."""

import json
import logging

from wpw.core.db import session_scope, utcnow
from wpw.core.logging import JsonFormatter
from wpw.core.models import EtlRun


def test_etl_run_is_admin_only_and_idempotent(client, user, admin):
    assert client.post("/etl/openmeteo/run", headers=user["headers"]).status_code == 403
    headers = {**admin["headers"], "Idempotency-Key": "demo-1"}
    first = client.post("/etl/openmeteo/run", headers=headers)
    assert first.status_code == 202 and first.headers["Location"] == f"/etl/runs/{first.json()['run_id']}"
    again = client.post("/etl/openmeteo/run", headers=headers)
    assert again.json()["run_id"] == first.json()["run_id"] and again.json()["reused"] is True
    assert client.post("/etl/weather/run", headers=admin["headers"]).status_code == 400


def test_ingestion_down_degrades_gracefully(client, admin, ingestion):
    with session_scope() as session:
        session.add(EtlRun(id="r1", source="icaen", request_key="k1", status="succeeded", fetched=10, stored=10,
                           created_at=utcnow(), finished_at=utcnow(), details={}))
    ingestion.available = False

    run = client.post("/etl/icaen/run", headers=admin["headers"])
    assert run.status_code == 503 and run.json()["error"]["code"] == "service_unavailable"

    results = client.get("/etl/icaen/results", headers=admin["headers"])  # stored data still served
    assert results.status_code == 200 and results.json()["served_from"] == "database"
    history = client.get("/etl/icaen/history?page=1&limit=5", headers=admin["headers"])
    assert history.json()["pagination"]["total"] == 1

    health = client.get("/health").json()
    assert health["status"] == "degraded"
    assert health["database"]["status"] == "up"
    assert health["ingestion_service"]["status"] == "unavailable"
    assert health["sources"]["icaen"]["last_successful_run"] is not None
    assert health["sources"]["openmeteo"]["status"] == "never_ran"


def test_favorites_are_private_to_each_user(client, user, admin):
    body = {"note": "Near home", "alert_metric": "opportunity_solar", "alert_threshold": 0.5}
    assert client.put("/me/favorites/33", json=body, headers=user["headers"]).status_code == 200
    assert client.put("/me/favorites/99", json=body, headers=user["headers"]).status_code == 404
    mine = client.get("/me/favorites", headers=user["headers"]).json()["items"]
    assert [f["county_code"] for f in mine] == ["33"]
    assert client.get("/me/favorites", headers=admin["headers"]).json()["items"] == []
    assert client.delete("/me/favorites/33", headers=user["headers"]).status_code == 204


def test_cors_only_allows_the_ui_origin(client):
    allowed = client.options("/health", headers={"Origin": "http://localhost:8080",
                                                 "Access-Control-Request-Method": "GET"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:8080"
    denied = client.options("/health", headers={"Origin": "https://evil.example",
                                                "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in denied.headers


def test_json_logs_carry_request_id_and_mask_secrets():
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "login", (), None)
    record.request_id = "abc-123"
    record.password = "Secret123"
    record.body = {"refresh_token": "xyz", "email": "a@b.c"}
    line = json.loads(JsonFormatter("api").format(record))
    assert line["request_id"] == "abc-123" and line["password"] == "***"
    assert line["body"] == {"refresh_token": "***", "email": "a@b.c"}


def test_admin_usage_and_raw_data(client, user, admin):
    client.get("/counties", headers=user["headers"])
    from wpw.api.middleware import usage_recorder
    usage_recorder.flush()
    usage = client.get("/admin/usage?hours=1", headers=admin["headers"])
    assert usage.status_code == 200
    paths = {e["path"] for e in usage.json()["per_endpoint"]}
    assert "/counties" in paths and "/auth/login" in paths
    assert client.get("/admin/usage", headers=user["headers"]).status_code == 403
    raw = client.get("/admin/raw/weather_daily?county=33", headers=admin["headers"])
    assert raw.status_code == 200 and raw.json()["pagination"]["total"] == 0
