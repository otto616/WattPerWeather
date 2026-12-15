"""Prova de càrrega de WattPerWeather (només contra la nostra pròpia API, mai contra les APIs públiques).

Ús (veure README.md):
    locust -f loadtests/locustfile.py --headless -u 10 -r 10 -t 60s --host http://localhost:8000
"""
from datetime import date

from locust import HttpUser, between, task

DAY = date.today().isoformat()


class AnalyticsUser(HttpUser):
    wait_time = between(0.05, 0.2)

    @task(5)
    def opportunity_ranking(self):
        # Endpoint analític que creua Open-Meteo i la Generalitat
        self.client.get(f"/analytics/opportunity-ranking?date={DAY}&tech=solar",
                        name="/analytics/opportunity-ranking")

    @task(2)
    def summary(self):
        self.client.get(f"/analytics/summary?date={DAY}", name="/analytics/summary")

    @task(2)
    def ranking_wind(self):
        self.client.get(f"/analytics/ranking?date={DAY}&tech=wind", name="/analytics/ranking")
