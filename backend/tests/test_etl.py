"""ETLs with the external APIs mocked: normalisation, idempotency, run manager."""

import time
from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from sqlalchemy import func, select

from wpw.core.counties import load_counties
from wpw.core.db import session_scope
from wpw.core.models import CapacityAggregate, EnergyProject, EtlRun, RiverDischargeDaily, WeatherDaily
from wpw.ingestion.etl.base import RunContext
from wpw.ingestion.etl.icaen import IcaenEtl
from wpw.ingestion.etl.openmeteo import OpenMeteoEtl
from wpw.ingestion.http_client import CircuitBreaker, ResilientClient
from wpw.ingestion.runner import RunManager

TODAY = date(2026, 6, 15)


def fake_open_meteo(request: httpx.Request) -> httpx.Response:
    params = {k: v[0] for k, v in parse_qs(urlparse(str(request.url)).query).items()}
    lats = params["latitude"].split(",")
    if "start_date" in params:
        start, end = date.fromisoformat(params["start_date"]), date.fromisoformat(params["end_date"])
    else:
        start = TODAY - timedelta(days=int(params["past_days"]))
        end = TODAY + timedelta(days=int(params["forecast_days"]) - 1)
    days = [(start + timedelta(days=i)).isoformat() for i in range((end - start).days + 1)]
    n = len(days)
    if "flood" in request.url.host:
        daily = {"time": days, "river_discharge": [5.0] * n}
    else:
        daily = {"time": days, "shortwave_radiation_sum": [20.0] * n, "sunshine_duration": [36000.0] * n,
                 "wind_speed_10m_mean": [18.0] * n, "wind_speed_10m_max": [40.0] * n,
                 "precipitation_sum": [1.0] * n, "snowfall_sum": [0.0] * n}
    body = [{"latitude": float(lat), "daily": daily} for lat in lats]
    return httpx.Response(200, json=body if len(body) > 1 else body[0], headers={"X-RateLimit-Cost": "1"})


def client_for(handler) -> ResilientClient:
    return ResilientClient("test", transport=httpx.MockTransport(handler), min_interval=0,
                           breaker=CircuitBreaker(3, 60), sleep=lambda s: None)


def counts():
    with session_scope() as session:
        return (session.scalar(select(func.count()).select_from(WeatherDaily)),
                session.scalar(select(func.count()).select_from(RiverDischargeDaily)))


def test_open_meteo_etl_normalises_and_is_idempotent(database):
    etl = OpenMeteoEtl(client_for(fake_open_meteo), history_days=10, forecast_days=3, today=TODAY,
                       sleep=lambda s: None)
    ctx = RunContext("run-1", "openmeteo")
    etl.run(ctx)
    assert ctx.final_status == "succeeded", ctx.error_messages
    first = counts()
    counties = len(load_counties())
    # 10 history days + 3 forecast days (today included) per county
    assert first[0] == counties * 13

    with session_scope() as session:
        row = session.get(WeatherDaily, ("33", TODAY - timedelta(days=5)))
        assert row.sunshine_hours == 10.0  # 36,000 s converted to hours
        assert row.is_forecast is False
        assert session.get(WeatherDaily, ("33", TODAY + timedelta(days=1))).is_forecast is True

    second_ctx = RunContext("run-2", "openmeteo")
    etl.run(second_ctx)
    assert counts() == first  # running twice creates no duplicates


def test_open_meteo_failure_is_recorded_per_step(database):
    def broken(request):
        return httpx.Response(500) if "flood" in request.url.host else fake_open_meteo(request)

    etl = OpenMeteoEtl(client_for(broken), history_days=5, forecast_days=2, today=TODAY, sleep=lambda s: None)
    ctx = RunContext("run-3", "openmeteo")
    etl.run(ctx)
    assert ctx.final_status == "partial"
    assert ctx.steps["river_discharge"]["status"] == "failed"
    assert ctx.steps["weather_archive"]["status"] == "succeeded"


def fake_socrata(request: httpx.Request) -> httpx.Response:
    params = {k: v[0] for k, v in parse_qs(urlparse(str(request.url)).query).items()}
    if params.get("$offset", "0") != "0":
        return httpx.Response(200, json=[])
    path = request.url.path
    if "dh5g-4nit" in path:  # one wind farm split over two municipalities (3 + 1 turbines)
        return httpx.Response(200, json=[
            # In service: no application number, total power only on the first row.
            {"nom": "Parc en servei", "pot_ncia_mw": "20", "municipi": "M9", "codi_municipi": "250009",
             "comarca": "Segarra", "codi_comarca": "32", "estat": "En servei", "aerogeneradors_al_municipi": "3"},
            {"nom": "Parc en servei", "pot_ncia_mw": "0", "municipi": "M8", "codi_municipi": "080008",
             "comarca": "Anoia", "codi_comarca": "06", "estat": "En servei", "aerogeneradors_al_municipi": "1"},
            {"sol_licitud": "W1", "nom": "Parc A", "pot_ncia_mw": "40", "municipi": "M1", "codi_municipi": "250001",
             "comarca": "Segarra", "codi_comarca": "32", "estat": "En servei", "n_m_aerogeneradors": "4",
             "aerogeneradors_al_municipi": "3"},
            {"sol_licitud": "W1", "nom": "Parc A", "pot_ncia_mw": "40", "municipi": "M2", "codi_municipi": "250002",
             "comarca": "Segarra", "codi_comarca": "32", "estat": "En servei", "n_m_aerogeneradors": "4",
             "aerogeneradors_al_municipi": "1"},
            {"sol_licitud": "W2", "nom": "Parc B", "pot_ncia_mw": "50", "municipi": "M3", "codi_municipi": "430001",
             "comarca": "Terra Alta", "codi_comarca": "37", "estat": "En tramitació"},
        ])
    if "ggx8-jkp4" in path:
        return httpx.Response(200, json=[
            {"sol_licitud": "S1", "nom": "PSFV", "pot_ncia_mw": "5", "municipi": "Lleida", "codi_municipi": "251207",
             "comarca": "Segrià", "codi_comarca": "33", "estat": "Autoritzat"}])
    if "2b4s-skfm" in path:
        row = {"codi_ine_comarca": "33", "comarca": "Segrià", "tecnologia": "Fotovoltaica",
               "tipus_us": "Residencial", "year": "2024"}
        if "NOT (" in params["$where"]:  # implausible group: a 300 MW "home"
            return httpx.Response(200, json=[{**row, "kw": "300000", "n": "1"}])
        return httpx.Response(200, json=[{**row, "kw": "2000", "n": "300"}])
    if "arbg-m6sq" in path:
        return httpx.Response(200, json=[{"comarca": "Pallars Sobirà", "tecnologia": "Hidroelèctrica",
                                          "any": "2023", "kw": "150000", "n": "12"}])
    return httpx.Response(404)


def test_icaen_etl_allocates_projects_and_corrects_units(database):
    ctx = RunContext("run-4", "icaen")
    IcaenEtl(client_for(fake_socrata)).run(ctx)
    assert ctx.final_status == "succeeded", ctx.error_messages
    with session_scope() as session:
        shares = {p.municipality_code: p.capacity_mw for p in session.scalars(
            select(EnergyProject).where(EnergyProject.project_id == "W1"))}
        assert shares == {"250001": 30.0, "250002": 10.0}  # 40 MW split by turbines
        assert session.get(EnergyProject, ("wind_farms", "W2", "430001")).status == "in_process"
        in_service = session.get(EnergyProject, ("wind_farms", "name:parc en servei", "250009"))
        assert in_service.status == "in_service" and in_service.capacity_mw == 15.0  # 20 MW x 3/4 turbines
        assert session.get(EnergyProject, ("wind_farms", "name:parc en servei", "080008")).capacity_mw == 5.0
        solar = session.get(CapacityAggregate, ("self_consumption", "33", "solar", 2024))
        # 2,000 kW for 300 homes; the 300,000 kW "home" is imputed the mean (6.67 kW)
        assert solar.capacity_mw == pytest.approx(2.0067, abs=1e-4)
        assert solar.installations == 301
        assert session.get(CapacityAggregate, ("production_register", "26", "hydro", 2023)).capacity_mw == 150.0


def test_run_manager_start_is_idempotent(database):
    class SlowEtl:
        def run(self, ctx):
            ctx.progress("working", fetched=1, stored=1)

    manager = RunManager({"icaen": SlowEtl}, max_workers=1)
    first = manager.start_run("icaen", "key-123")
    again = manager.start_run("icaen", "key-123")
    assert again.run_id == first.run_id and again.reused is True
    for _ in range(50):
        if manager.get_run(first.run_id).status == "succeeded":
            break
        time.sleep(0.05)
    events = list(manager.watch(first.run_id))
    assert events[-1].finished and events[-1].stored == 1
    with session_scope() as session:
        assert session.scalar(select(func.count()).select_from(EtlRun)) == 1
    manager.shutdown()


def socrata_without_self_consumption(request: httpx.Request) -> httpx.Response:
    """The portal as it answers since 16 Dec 2026: the self-consumption dataset needs a login."""
    if "2b4s-skfm" in request.url.path:
        return httpx.Response(403, json={"error": True, "message": "You must be logged in to access this resource"})
    return fake_socrata(request)


def test_self_consumption_403_on_a_fresh_database_loads_the_bundled_snapshot(database):
    ctx = RunContext("run-5", "icaen")
    IcaenEtl(client_for(socrata_without_self_consumption)).run(ctx)
    step = ctx.steps["self_consumption"]
    assert ctx.final_status == "partial" and step["status"] == "failed" and "403" in step["error"]
    assert step["fallback"].startswith("loaded the snapshot of 2026-12-15")
    with session_scope() as session:
        total = session.scalar(select(func.sum(CapacityAggregate.capacity_mw))
                               .where(CapacityAggregate.dataset == "self_consumption"))
    assert total == pytest.approx(3073.2, abs=0.5)          # the aggregates of the last good download
    assert ctx.steps["production_register"]["status"] == "succeeded"   # the other datasets are unaffected


def test_self_consumption_403_keeps_the_data_already_stored(database):
    IcaenEtl(client_for(fake_socrata)).run(RunContext("run-6", "icaen"))   # a good run first
    ctx = RunContext("run-7", "icaen")
    IcaenEtl(client_for(socrata_without_self_consumption)).run(ctx)
    assert ctx.steps["self_consumption"]["fallback"].startswith("kept the")
    with session_scope() as session:
        solar = session.get(CapacityAggregate, ("self_consumption", "33", "solar", 2024))
        assert solar.installations == 301                    # untouched, not replaced by the snapshot
