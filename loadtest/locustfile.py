"""Load test of WattPerWeather (N2). Runs only against our own platform.

Scenarios (selected with LOCUST_SCENARIO):

* ``platform`` (default): a dashboard user hitting
    - GET /analytics/opportunity-ranking   (analytical, both sources)
    - GET /analytics/potential-vs-installed (analytical, both sources)
    - GET /counties                         (simple read)
* ``grpc_hop`` (Module E, E3): the same operation with and without the internal
  gRPC call: GET /etl/openmeteo/results?transport=grpc vs ?transport=db.

All virtual users share one account, created once (the login endpoint is
rate-limited per IP; raise USER_RATE_LIMIT_PER_MINUTE on the API while testing).
"""

from __future__ import annotations

import json
import os
import threading
import urllib.error
import urllib.request
import uuid

from locust import HttpUser, between, task

SCENARIO = os.getenv("LOCUST_SCENARIO", "platform")
_lock = threading.Lock()
_token: dict[str, str] = {}


def _post(host: str, path: str, body: dict) -> tuple[int, dict]:
    request = urllib.request.Request(f"{host}{path}", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, {}


def token_for(host: str, email: str, password: str, register: bool) -> str:
    """Set-up calls go outside Locust's client so they do not count in the statistics."""
    with _lock:
        if email not in _token:
            if register:
                _post(host, "/auth/register", {"email": email, "password": password, "full_name": "Load test"})
            status, body = _post(host, "/auth/login", {"email": email, "password": password})
            if status != 200:
                raise RuntimeError(f"load-test login failed with HTTP {status}")
            _token[email] = body["access_token"]
        return _token[email]


class _AuthenticatedUser(HttpUser):
    abstract = True
    # Think time between requests of one virtual user (seconds).
    wait_time = between(float(os.getenv("WAIT_MIN", "0.1")), float(os.getenv("WAIT_MAX", "0.5")))
    credentials = ("", "", False)

    def on_start(self):
        email, password, register = self.credentials
        self.client.headers["Authorization"] = f"Bearer {token_for(self.host, email, password, register)}"

    def _get(self, path: str, name: str):
        self.client.get(path, name=name, headers={"X-Request-ID": str(uuid.uuid4())})


class DashboardUser(_AuthenticatedUser):
    """Scenario ``platform``: two analytical endpoints and one simple read."""

    abstract = SCENARIO != "platform"
    credentials = (os.getenv("LOAD_EMAIL", "loadtest@example.com"), "LoadTest123", True)

    @task(3)
    def opportunity_ranking(self):
        self._get("/analytics/opportunity-ranking?technology=all&limit=50", "analytics/opportunity-ranking")

    @task(2)
    def potential_vs_installed(self):
        self._get("/analytics/potential-vs-installed?technology=solar", "analytics/potential-vs-installed")

    @task(2)
    def counties(self):
        self._get("/counties", "counties")


class GrpcHopUser(_AuthenticatedUser):
    """Scenario ``grpc_hop`` (E3): the same read with and without the internal gRPC call."""

    abstract = SCENARIO != "grpc_hop"
    credentials = (os.getenv("ADMIN_EMAIL", ""), os.getenv("ADMIN_PASSWORD", ""), False)

    @task
    def results_via_grpc(self):
        self._get("/etl/openmeteo/results?transport=grpc", "etl/results via gRPC")

    @task
    def results_via_db(self):
        self._get("/etl/openmeteo/results?transport=db", "etl/results direct DB")
