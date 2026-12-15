"""Backend hardening found in the pre-delivery audit."""

from datetime import timedelta

import pytest
from pydantic import ValidationError

from wpw.api.middleware import purge_request_log
from wpw.core.config import Settings
from wpw.core.db import session_scope, utcnow
from wpw.core.models import RequestLog


def test_production_refuses_the_default_secrets():
    with pytest.raises(RuntimeError, match="default secret"):
        Settings(environment="production").require_real_secrets("jwt_secret", "internal_grpc_token")
    with pytest.raises(RuntimeError, match="INTERNAL_GRPC_TOKEN"):
        Settings(environment="production", jwt_secret="a-long-random-secret-for-jwt-signing") \
            .require_real_secrets("jwt_secret", "internal_grpc_token")


def test_production_refuses_the_env_example_placeholders():
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        Settings(environment="production", jwt_secret="change-me-to-a-long-random-string",
                 internal_grpc_token="another-long-random-secret-for-grpc").require_real_secrets("jwt_secret")


def test_each_service_checks_only_the_secrets_it_uses():
    # the ingestion service has no JWT_SECRET in its environment and must still start in production
    Settings(environment="production", internal_grpc_token="another-long-random-secret-for-grpc") \
        .require_real_secrets("internal_grpc_token")


def test_development_keeps_working_with_defaults():
    Settings(environment="development").require_real_secrets("jwt_secret", "internal_grpc_token")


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
