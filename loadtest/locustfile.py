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

import os
import threading
import uuid

from locust import HttpUser, between, task

SCENARIO = os.getenv("LOCUST_SCENARIO", "platform")
_lock = threading.Lock()
_token: dict[str, str] = {}


def token_for(client, email: str, password: str, register: bool) -> str:
    with _lock:
        if email not in _token:
            if register:
                client.post("/auth/register", json={"email": email, "password": password,
                                                    "full_name": "Load test"}, name="setup")
            response = client.post("/auth/login", json={"email": email, "password": password}, name="setup")
            response.raise_for_status()
            _token[email] = response.json()["access_token"]
        return _token[email]


class DashboardUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        if SCENARIO == "grpc_hop":
            email, password, register = os.environ["ADMIN_EMAIL"], os.environ["ADMIN_PASSWORD"], False
        else:
            email, password, register = os.getenv("LOAD_EMAIL", "loadtest@example.com"), "LoadTest123", True
        self.client.headers["Authorization"] = f"Bearer {token_for(self.client, email, password, register)}"

    def _get(self, path: str, name: str):
        self.client.get(path, name=name, headers={"X-Request-ID": str(uuid.uuid4())})

    @task(3)
    def opportunity_ranking(self):
        if SCENARIO == "platform":
            self._get("/analytics/opportunity-ranking?technology=all&limit=50", "analytics/opportunity-ranking")

    @task(2)
    def potential_vs_installed(self):
        if SCENARIO == "platform":
            self._get("/analytics/potential-vs-installed?technology=solar", "analytics/potential-vs-installed")

    @task(2)
    def counties(self):
        if SCENARIO == "platform":
            self._get("/counties", "counties")

    @task(3)
    def results_via_grpc(self):
        if SCENARIO == "grpc_hop":
            self._get("/etl/openmeteo/results?transport=grpc", "etl/results via gRPC")

    @task(3)
    def results_via_db(self):
        if SCENARIO == "grpc_hop":
            self._get("/etl/openmeteo/results?transport=db", "etl/results direct DB")
