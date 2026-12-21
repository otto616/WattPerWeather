"""Robustness review before delivery: odd input always gets a clear 4xx in the common error
format, and expired refresh tokens are purged without touching the valid ones."""

from datetime import timedelta

import pytest

from wpw.api.middleware import purge_expired_refresh_tokens
from wpw.core.db import session_scope, utcnow
from wpw.core.models import RefreshToken

ODD_REQUESTS = [
    # (method, path, expected status)
    ("get", "/analytics/counties/99/profile", 404),                      # county that does not exist
    ("get", "/analytics/counties/abc/weather", 400),                     # malformed county code
    ("get", "/analytics/opportunity-ranking?date_from=2025-05-01&date_to=2025-01-01", 400),  # inverted dates
    ("get", "/analytics/weather/ranking?date_from=2019-01-01&date_to=2025-01-01", 400),     # period too long
    ("get", "/analytics/opportunity-ranking?date_from=nodate", 400),     # not a date
    ("get", "/analytics/opportunity-ranking?limit=1000", 400),           # page size over the limit
    ("get", "/analytics/opportunity-ranking?page=0", 400),               # pages start at 1
    ("get", "/analytics/opportunity-ranking?technology=nuclear", 400),   # unknown technology
    ("get", "/analytics/opportunity-ranking?min_score=2", 400),          # score is 0..1
    ("get", "/analytics/summary?top=50", 400),
    ("get", "/users?limit=1000", 400),
    ("get", "/users?role=god", 400),
    ("get", "/users/999999", 404),
    ("get", "/users/abc", 400),
    ("get", "/etl/foo/history", 400),                                    # unknown source
    ("post", "/etl/foo/run", 400),
    ("get", "/etl/openmeteo/history?limit=1000", 400),
    ("get", "/etl/runs/nope", 404),
    ("get", "/admin/raw/nope", 400),
    ("get", "/admin/raw/weather_daily?limit=100000", 400),
    ("delete", "/me/favorites/01", 404),                                 # not following it
    ("get", "/nonexistent", 404),
    ("delete", "/counties", 405),
]


@pytest.mark.parametrize("method,path,status", ODD_REQUESTS, ids=[f"{m} {p}" for m, p, _ in ODD_REQUESTS])
def test_odd_requests_get_a_clear_error_in_the_common_format(client, admin, method, path, status):
    response = getattr(client, method)(path, headers=admin["headers"])
    assert response.status_code == status, response.text
    error = response.json()["error"]
    assert error["message"] and error["code"] and error["request_id"]
    assert isinstance(error["details"], list)


def test_malformed_json_body_is_a_400_in_the_common_format(client):
    response = client.post("/auth/login", content=b"{not json", headers={"content-type": "application/json"})
    assert response.status_code == 400
    assert "request_id" in response.json()["error"]


def test_garbage_bearer_token_is_a_401(client):
    response = client.get("/counties", headers={"Authorization": "Bearer garbage"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_purge_removes_expired_refresh_tokens_and_keeps_valid_ones(client, user):
    now = utcnow()
    with session_scope() as session:
        user_id = session.query(RefreshToken).one().user_id     # the token issued by the login
        session.add_all([
            RefreshToken(jti="old-expired", user_id=user_id, family_id="f1", expires_at=now - timedelta(days=10)),
            RefreshToken(jti="just-expired", user_id=user_id, family_id="f2", expires_at=now - timedelta(hours=1)),
        ])
    assert purge_expired_refresh_tokens() == 1          # only the one past the 1-day grace period
    with session_scope() as session:
        assert {t.jti for t in session.query(RefreshToken)} >= {"just-expired"}
        assert session.get(RefreshToken, "old-expired") is None
    # the valid token from the login still works after the purge
    assert client.post("/auth/refresh", json={"refresh_token": user["refresh_token"]}).status_code == 200
