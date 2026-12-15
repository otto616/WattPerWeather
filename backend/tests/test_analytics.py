"""Analytical endpoints with a small, known dataset."""

from datetime import date, timedelta

import pytest

from wpw.core.db import session_scope, utcnow
from wpw.core.models import CapacityAggregate, EnergyProject, EtlRun, RiverDischargeDaily, WeatherDaily

END = date.today() - timedelta(days=1)
START = END - timedelta(days=9)
PERIOD = f"date_from={START}&date_to={END}"

# county: (radiation MJ/m², wind km/h, river m³/s)
WEATHER = {"33": (20.0, 10.0, 50.0), "32": (18.0, 25.0, 2.0), "13": (16.0, 12.0, 1.0), "26": (14.0, 8.0, 30.0)}


@pytest.fixture()
def seeded(database):
    with session_scope() as session:
        for code, (radiation, wind, flow) in WEATHER.items():
            for i in range(10):
                day = START + timedelta(days=i)
                session.add(WeatherDaily(county_code=code, date=day, radiation_mj_m2=radiation, sunshine_hours=8,
                                         wind_mean_kmh=wind, wind_max_kmh=wind * 2, precipitation_mm=1,
                                         snowfall_cm=0, is_forecast=False))
                session.add(RiverDischargeDaily(county_code=code, date=day, discharge_max_m3s=flow,
                                                discharge_mean_m3s=flow / 2, points=3, is_forecast=False))
        # Barcelonès (146 km²) is crowded with solar; Segrià (1,396 km²) has little.
        session.add(CapacityAggregate(dataset="self_consumption", county_code="13", technology="solar",
                                      year=2024, capacity_mw=100, installations=5000))
        session.add(CapacityAggregate(dataset="self_consumption", county_code="33", technology="solar",
                                      year=2024, capacity_mw=10, installations=400))
        session.add(CapacityAggregate(dataset="production_register", county_code="26", technology="hydro",
                                      year=2023, capacity_mw=300, installations=20))
        session.add(EnergyProject(dataset="wind_farms", project_id="W1", municipality_code="250001", name="Parc",
                                  technology="wind", county_code="32", municipality="M", capacity_mw=40,
                                  total_capacity_mw=40, status="in_process", status_raw="En tramitació"))
        for source in ("openmeteo", "icaen"):
            session.add(EtlRun(id=f"r-{source}", source=source, request_key=f"k-{source}", status="succeeded",
                               created_at=utcnow(), finished_at=utcnow(), details={}))
    return True


def test_opportunity_ranking_combines_potential_and_saturation(client, user, seeded):
    response = client.get(f"/analytics/opportunity-ranking?technology=solar&{PERIOD}", headers=user["headers"])
    assert response.status_code == 200
    body = response.json()
    items = {i["code"]: i for i in body["items"]}
    # Segrià: best radiation (potential 1) and density 10/1396 vs Barcelonès 100/146 -> saturation ~0.01
    assert items["33"]["rank"] == 1
    assert items["33"]["potential"]["solar"] == 1.0
    assert items["33"]["score"] == pytest.approx(1.0 * (1 - items["33"]["saturation"]["solar"]), abs=1e-3)
    # Barcelonès is the most crowded county, so its opportunity is 0 despite decent sun.
    assert items["13"]["saturation"]["solar"] == 1.0 and items["13"]["score"] == 0.0
    assert body["pagination"]["total"] == 4
    # 39 counties have no weather data: reported, not hidden.
    quality = body["data_quality"]
    assert quality["complete"] is False
    assert len(quality["coverage"]["weather"]["counties_without_data"]) == 39


def test_potential_vs_installed_reports_correlation(client, user, seeded):
    response = client.get(f"/analytics/potential-vs-installed?technology=hydro&{PERIOD}", headers=user["headers"])
    assert response.status_code == 200
    body = response.json()
    pallars = next(i for i in body["items"] if i["code"] == "26")
    assert pallars["installed_mw"] == 300 and pallars["saturation"] == 1.0
    assert body["correlation"]["counties"] == 4
    assert -1 <= body["correlation"]["pearson_r"] <= 1
    assert "interpretation" in body["correlation"]
    assert body["data_quality"]["sources"]["icaen"]["stale"] is False


def test_pipeline_verdicts(client, user, seeded):
    body = client.get(f"/analytics/pipeline?technology=wind&{PERIOD}", headers=user["headers"]).json()
    segarra = next(i for i in body["items"] if i["code"] == "32")
    assert segarra["potential"] == 1.0 and segarra["pipeline_mw"] == 40 and segarra["verdict"] == "well_placed"
    assert body["summary"]["pipeline_mw"] == 40


def test_weather_ranking_and_monthly_history(client, user, seeded):
    ranking = client.get(f"/analytics/weather/ranking?metric=wind&{PERIOD}", headers=user["headers"]).json()
    assert ranking["items"][0]["code"] == "32"
    history = client.get(f"/analytics/counties/33/weather?granularity=day&{PERIOD}", headers=user["headers"])
    assert history.status_code == 200
    series = history.json()["series"]
    assert len(series) == 10 and series[0]["radiation_mj_m2"] == 20.0 and series[0]["river_discharge_m3s"] == 50.0


def test_analytics_validate_parameters(client, user, seeded):
    bad_range = client.get(f"/analytics/summary?date_from={END}&date_to={START}", headers=user["headers"])
    assert bad_range.status_code == 400 and bad_range.json()["error"]["code"] == "bad_request"
    bad_enum = client.get("/analytics/opportunity-ranking?technology=nuclear", headers=user["headers"])
    assert bad_enum.status_code == 400 and bad_enum.json()["error"]["code"] == "validation_error"
    assert client.get("/analytics/counties/99/profile", headers=user["headers"]).status_code == 404
    assert client.get("/analytics/summary").status_code == 401


def test_summary_and_profile(client, user, seeded):
    summary = client.get(f"/analytics/summary?{PERIOD}", headers=user["headers"]).json()
    assert summary["technologies"]["solar"]["most_crowded"][0]["code"] == "13"
    assert summary["technologies"]["hydro"]["installed_mw"] == 300
    profile = client.get(f"/analytics/counties/33/profile?{PERIOD}", headers=user["headers"]).json()
    assert profile["rank"]["solar"] == 1
    assert profile["capacity_trend"]["self_consumption:solar"][0]["capacity_mw"] == 10


def test_county_quality_is_scoped_to_that_county(client, user, seeded):
    quality = client.get(f"/analytics/counties/33/profile?{PERIOD}", headers=user["headers"]).json()["data_quality"]
    assert quality["coverage"]["weather"]["counties_without_data"] == []
    assert quality["complete"] is True
    other = client.get(f"/analytics/counties/01/weather?{PERIOD}", headers=user["headers"]).json()["data_quality"]
    assert other["coverage"]["weather"]["counties_without_data"] == ["01"]


# ------------------------------------------------------------------ saturation
def test_saturation_reference_ignores_one_extreme_county():
    from wpw.api.services.analytics import saturation_reference

    densities = [0.0] * 30 + [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 1000.0]
    # The 90th percentile of the counties that have anything installed, not the maximum:
    # a single outlier must not make every other county look empty.
    assert saturation_reference(densities) == 9.0
    assert saturation_reference([0.0, 0.0]) == 0.0
    assert saturation_reference([]) == 0.0


def test_saturation_is_clamped_to_one_for_the_most_built_up_counties(client, user, seeded):
    response = client.get(f"/analytics/opportunity-ranking?technology=solar&{PERIOD}", headers=user["headers"])
    items = {i["code"]: i for i in response.json()["items"]}
    assert 0 <= items["33"]["saturation"]["solar"] <= 1
    assert items["13"]["saturation"]["solar"] == 1.0
