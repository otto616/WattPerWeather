from datetime import date

import httpx
import pytest
import respx

from app.clients.http import ExternalSourceError
from app.data.zones import RIVER_POINTS, ZONES
from app.db.models import RiverDischarge, WeatherDaily
from app.etl.openmeteo import FLOOD_URL, FORECAST_URL, run_openmeteo, wind_capacity_factor

DAYS = ["2026-12-14", "2026-12-15", "2026-12-16"]


def _locations(request: httpx.Request) -> int:
    return len(request.url.params["latitude"].split(","))


def _forecast_response(request: httpx.Request, *, mutate=None) -> httpx.Response:
    items = []
    for _ in range(_locations(request)):
        hourly_time = [f"{d}T{h:02d}:00" for d in DAYS for h in range(24)]
        item = {
            "hourly": {"time": hourly_time, "wind_speed_100m": [8.0] * len(hourly_time)},
            "daily": {
                "time": list(DAYS),
                "shortwave_radiation_sum": [7.2, 3.6, 10.8],  # MJ/m2 -> 2, 1, 3 kWh/m2
                "precipitation_sum": [0.0, 1.5, 0.2],
                "snowfall_sum": [0.0, 0.0, 0.4],
            },
        }
        items.append(item)
    if mutate:
        mutate(items)
    return httpx.Response(200, json=items)


def _flood_response(request: httpx.Request) -> httpx.Response:
    items = [
        {"daily": {"time": list(DAYS), "river_discharge": [10.0, 12.5, 11.0]}}
        for _ in range(_locations(request))
    ]
    return httpx.Response(200, json=items)


@pytest.fixture
def client():
    with httpx.Client() as c:
        yield c


def test_wind_capacity_factor_curve():
    assert wind_capacity_factor(None) is None
    assert wind_capacity_factor(2.9) == 0.0
    assert wind_capacity_factor(3.0) == 0.0
    assert wind_capacity_factor(12.0) == pytest.approx(1.0)
    assert wind_capacity_factor(20.0) == 1.0
    assert wind_capacity_factor(25.0) == 1.0
    assert wind_capacity_factor(26.0) == 0.0
    assert 0.0 < wind_capacity_factor(8.0) < 1.0


@respx.mock
def test_stores_daily_rows_for_all_zones(session, client):
    respx.get(FORECAST_URL).mock(side_effect=_forecast_response)
    respx.get(FLOOD_URL).mock(side_effect=_flood_response)

    result = run_openmeteo(session, client, sleep=lambda s: None)

    assert session.query(WeatherDaily).count() == len(ZONES) * len(DAYS)
    assert session.query(RiverDischarge).count() == len(RIVER_POINTS) * len(DAYS)
    assert result.stored == len(ZONES) * len(DAYS) + len(RIVER_POINTS) * len(DAYS)
    assert result.errors == []
    row = session.get(WeatherDaily, (ZONES[0].code, date(2026, 12, 15), "forecast"))
    assert row.solar_kwh_m2 == pytest.approx(1.0)
    assert row.precip_mm == 1.5
    assert 0.0 < row.wind_cf < 1.0


@respx.mock
def test_rerun_creates_no_duplicates(session, client):
    respx.get(FORECAST_URL).mock(side_effect=_forecast_response)
    respx.get(FLOOD_URL).mock(side_effect=_flood_response)

    run_openmeteo(session, client, sleep=lambda s: None)
    run_openmeteo(session, client, sleep=lambda s: None)

    assert session.query(WeatherDaily).count() == len(ZONES) * len(DAYS)
    assert session.query(RiverDischarge).count() == len(RIVER_POINTS) * len(DAYS)


@respx.mock
def test_null_values_are_skipped_not_fatal(session, client):
    def punch_holes(items):
        items[0]["daily"]["shortwave_radiation_sum"][1] = None
        items[0]["hourly"]["wind_speed_100m"][24:48] = [None] * 24  # tot un dia sense vent
        items[1]["daily"]["shortwave_radiation_sum"] = [None, None, None]
        items[1]["daily"]["precipitation_sum"] = [None, None, None]
        items[1]["daily"]["snowfall_sum"] = [None, None, None]
        items[1]["hourly"]["wind_speed_100m"] = [None] * len(items[1]["hourly"]["time"])

    respx.get(FORECAST_URL).mock(side_effect=lambda r: _forecast_response(r, mutate=punch_holes))
    respx.get(FLOOD_URL).mock(side_effect=_flood_response)

    run_openmeteo(session, client, sleep=lambda s: None)  # no ha de petar

    hole = session.get(WeatherDaily, (ZONES[0].code, date(2026, 12, 15), "forecast"))
    assert hole.solar_kwh_m2 is None and hole.wind_cf is None and hole.precip_mm == 1.5
    # una comarca amb tot a null no deixa files buides
    assert session.query(WeatherDaily).filter_by(zone_code=ZONES[1].code).count() == 0


@respx.mock
def test_source_down_raises_external_error(session, client):
    respx.get(FORECAST_URL).mock(return_value=httpx.Response(503))
    with pytest.raises(ExternalSourceError):
        run_openmeteo(session, client, sleep=lambda s: None)
    assert session.query(WeatherDaily).count() == 0


@respx.mock
def test_flood_failure_keeps_weather_and_is_reported(session, client):
    respx.get(FORECAST_URL).mock(side_effect=_forecast_response)
    respx.get(FLOOD_URL).mock(return_value=httpx.Response(500))

    result = run_openmeteo(session, client, sleep=lambda s: None)

    assert session.query(WeatherDaily).count() == len(ZONES) * len(DAYS)
    assert session.query(RiverDischarge).count() == 0
    assert result.errors and "flood" in result.errors[0].lower()
