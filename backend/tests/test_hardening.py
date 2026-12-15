"""Backend hardening found in the pre-delivery audit."""

from datetime import timedelta

import pytest
from pydantic import ValidationError

from wpw.api.middleware import purge_request_log
from wpw.core.config import Settings
from wpw.core.db import session_scope, utcnow
from wpw.core.models import RequestLog


def test_production_refuses_the_default_secrets():
    with pytest.raises(ValidationError, match="default secret"):
        Settings(environment="production")  # JWT_SECRET / INTERNAL_GRPC_TOKEN not provided
    with pytest.raises(ValidationError, match="default secret"):
        Settings(environment="production", jwt_secret="a-long-random-secret-for-jwt-signing")


def test_production_refuses_the_env_example_placeholders():
    with pytest.raises(ValidationError, match="default secret"):
        Settings(environment="production", jwt_secret="change-me-to-a-long-random-string",
                 internal_grpc_token="another-long-random-secret-for-grpc")


def test_production_accepts_real_secrets_and_development_keeps_defaults():
    settings = Settings(environment="production", jwt_secret="a-long-random-secret-for-jwt-signing",
                        internal_grpc_token="another-long-random-secret-for-grpc")
    assert settings.environment == "production"
    assert Settings(environment="development").jwt_secret  # local runs and tests still work


def _log(ts):
    return {"ts": ts, "method": "GET", "path": "/counties", "status": 200, "duration_ms": 1.0,
            "user_id": None, "request_id": "r" * 36}


def test_purge_request_log_removes_only_rows_older_than_the_retention(database):
    now = utcnow()
    with session_scope() as session:
        session.add_all([RequestLog(**_log(now - timedelta(days=40))), RequestLog(**_log(now - timedelta(days=2)))])
    assert purge_request_log(30) == 1
    with session_scope() as session:
        assert session.query(RequestLog).count() == 1
