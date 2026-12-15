from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.db.models import InstalledCapacity, RiverDischarge, RiverPoint, WeatherDaily
from app.db.session import get_session
from app.main import app

D = date(2026, 12, 15)


def _cap(session, source, zone, tech, status, kw=None, n=None, year=0):
    session.add(InstalledCapacity(source=source, zone_code=zone, tech=tech, status=status,
                                  ref_year=year, power_kw=kw, n_items=n))


@pytest.fixture
def api(session):
    # Clima del dia D: Noguera molt sol, Segrià i Urgell sol mitjà, Segarra amb nuls.
    for zone, solar, wind in [("segria", 3.5, 0.2), ("urgell", 3.5, 0.9), ("noguera", 7.0, 0.1),
                              ("segarra", None, None)]:
        session.add(WeatherDaily(zone_code=zone, day=D, kind="forecast", solar_kwh_m2=solar,
                                 wind_cf=wind, precip_mm=0.0))
    # Capacitat: Segrià molt saturat de solar, Urgell poc, Noguera res.
    _cap(session, "registry", "segria", "solar", "in_service", kw=20000, year=2023)
    _cap(session, "registry", "urgell", "solar", "in_service", kw=500, year=2023)
    _cap(session, "solarplants", "urgell", "solar", "in_service", kw=1000, n=1)
    _cap(session, "windfarms", "segarra", "wind", "in_service", kw=10000, n=2)
    _cap(session, "windfarms", "segarra", "wind", "planned", kw=8000, n=2)
    _cap(session, "solarplants", "noguera", "solar", "planned", kw=50000, n=3)
    # Cabal del Segre a Lleida: 40 dies creixents, avui és el màxim.
    point = session.query(RiverPoint).filter_by(zone_code="segria").first()
    for i in range(40):
        session.add(RiverDischarge(point_id=point.id, day=D - timedelta(days=39 - i), m3s=float(i + 1)))
    session.commit()
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def _codes(body):
    return [row["zone"] for row in body["data"]]


def test_ranking_orders_counties_by_index(api):
    body = api.get("/analytics/ranking", params={"date": "2026-12-15", "tech": "solar"}).json()
    assert _codes(body)[0] == "noguera"
    assert body["data"][0]["index"] == pytest.approx(1.0)
    assert "segarra" not in _codes(body)  # solar nul: fora del rànquing, no peta
    wind = api.get("/analytics/ranking", params={"date": "2026-12-15", "tech": "wind"}).json()
    assert _codes(wind)[0] == "urgell"


def test_null_weather_marks_data_quality_incomplete(api):
    dq = api.get("/analytics/ranking", params={"date": "2026-12-15", "tech": "solar"}).json()["data_quality"]
    assert dq["complete"] is False and any("segarra" in m for m in dq["missing"])
    assert dq["sources"]["openmeteo"]["latest_day"] == "2026-12-15"
    assert dq["sources"]["generalitat"]["latest_year"] == 2023


def test_a_day_without_data_is_incomplete_not_an_error(api):
    r = api.get("/analytics/ranking", params={"date": "2030-01-01", "tech": "solar"})
    assert r.status_code == 200
    assert r.json()["data"] == [] and r.json()["data_quality"]["complete"] is False


def test_opportunity_prefers_low_saturation(api):
    body = api.get("/analytics/opportunity-ranking", params={"date": "2026-12-15", "tech": "solar"}).json()
    order = _codes(body)
    assert order[0] == "noguera"                       # molt sol i res instal·lat
    assert order.index("urgell") < order.index("segria")  # mateix sol, però Segrià està saturat
    seg = next(r for r in body["data"] if r["zone"] == "segria")
    assert seg["saturation"] == pytest.approx(1.0) and seg["opportunity"] == pytest.approx(0.0)


def test_pipeline_lists_planned_projects(api):
    body = api.get("/analytics/pipeline", params={"date": "2026-12-15", "tech": "wind"}).json()
    row = body["data"][0]
    assert row["zone"] == "segarra" and row["planned_kw"] == 8000 and row["planned_n"] == 2
    assert row["in_service_kw"] == 10000 and row["resource_index"] is None  # sense clima, però es llista
    solar = api.get("/analytics/pipeline", params={"date": "2026-12-15", "tech": "solar"}).json()
    assert solar["data"][0]["zone"] == "noguera" and solar["data"][0]["resource_index"] == pytest.approx(1.0)


def test_potential_vs_installed_for_one_county(api):
    body = api.get("/analytics/zones/segria/potential-vs-installed",
                   params={"date": "2026-12-15", "tech": "solar"}).json()
    d = body["data"]
    assert d["resource_index"] == pytest.approx(0.5) and d["installed_kw"] == 20000
    assert d["kw_per_km2"] == pytest.approx(20000 / 1396)


def test_timeseries_returns_the_days_in_range(api):
    body = api.get("/analytics/zones/segria/timeseries",
                   params={"from": "2026-12-14", "to": "2026-12-15", "tech": "solar"}).json()
    assert [p["day"] for p in body["data"]] == ["2026-12-15"]
    assert body["data_quality"]["complete"] is False  # falta el 14


def test_hydro_works_for_counties_with_river_points_and_lists_the_rest_as_missing(api):
    body = api.get("/analytics/ranking", params={"date": "2026-12-15", "tech": "hydro"}).json()
    assert _codes(body) == ["segria"] and body["data"][0]["index"] == pytest.approx(1.0)
    assert body["data_quality"]["complete"] is False


def test_summary_has_best_zone_per_tech(api):
    body = api.get("/analytics/summary", params={"date": "2026-12-15"}).json()
    techs = body["data"]["technologies"]
    assert techs["solar"]["best_opportunity"]["zone"] == "noguera"
    assert techs["wind"]["best_opportunity"]["zone"] == "urgell"
    assert techs["hydro"]["best_opportunity"]["zone"] == "segria"
    assert techs["solar"]["installed_kw_total"] == 21500


@pytest.mark.parametrize("path, params", [
    ("/analytics/ranking", {"date": "2026-12-15", "tech": "coal"}),
    ("/analytics/ranking", {"date": "not-a-date", "tech": "solar"}),
    ("/analytics/opportunity-ranking", {"tech": "solar"}),
    ("/analytics/zones/segria/timeseries", {"from": "2026-12-15", "to": "2026-12-01", "tech": "solar"}),
    ("/analytics/zones/segria/timeseries", {"from": "2020-01-01", "to": "2026-12-01", "tech": "solar"}),
])
def test_invalid_parameters_return_422(api, path, params):
    assert api.get(path, params=params).status_code == 422


def test_unknown_county_is_404(api):
    r = api.get("/analytics/zones/atlantida/timeseries",
                params={"from": "2026-12-14", "to": "2026-12-15", "tech": "solar"})
    assert r.status_code == 404


def test_results_are_cached_until_an_etl_finishes(api, session, monkeypatch):
    from sqlalchemy.orm import sessionmaker
    from app.db.session import get_session_factory
    from app.etl import runner
    from app.etl.result import EtlResult

    params = {"date": "2026-12-15", "tech": "solar"}
    assert _codes(api.get("/analytics/ranking", params=params).json())[0] == "noguera"

    session.query(WeatherDaily).filter_by(zone_code="noguera", day=D).update({"solar_kwh_m2": 0.7})
    session.commit()
    # encara en memòria cau: la dada nova no es veu
    assert _codes(api.get("/analytics/ranking", params=params).json())[0] == "noguera"

    app.dependency_overrides[get_session_factory] = lambda: sessionmaker(bind=session.get_bind(), expire_on_commit=False)
    monkeypatch.setitem(runner.SOURCES, "openmeteo", lambda s, c: EtlResult(fetched=1, stored=1))
    api.post("/etl/openmeteo/run")  # un ETL correcte buida la memòria cau
    assert _codes(api.get("/analytics/ranking", params=params).json())[0] != "noguera"


def test_a_failed_validation_is_not_cached_as_a_result(api):
    r = api.get("/analytics/zones/atlantida/potential-vs-installed", params={"date": "2026-12-15", "tech": "solar"})
    assert r.status_code == 404
