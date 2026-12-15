import httpx
import pytest
import respx

from app.db.models import InstalledCapacity
from app.etl.generalitat import BASE, DATASETS, run_generalitat


@pytest.fixture
def client():
    with httpx.Client() as c:
        yield c


def _mock_all(registry=None, windfarms=None, plants=None, selfcons=None):
    """Simula els quatre conjunts de dades de la Generalitat (Socrata)."""
    def registry_handler(request: httpx.Request) -> httpx.Response:
        select = request.url.params["$select"]
        if "max(any)" in select:
            return httpx.Response(200, json=[{"y": "2023"}])
        assert "any = 2023" in request.url.params["$where"].replace("=", " = ").replace("  ", " ")
        return httpx.Response(200, json=registry if registry is not None else [
            {"comarca": "Segrià", "tecnologia": "Hidroelèctrica", "kw": "1000.5"},
            {"comarca": "Segrià", "tecnologia": "Fotovoltaica", "kw": "250"},
        ])

    respx.get(f"{BASE}/{DATASETS['registry']}.json").mock(side_effect=registry_handler)
    respx.get(f"{BASE}/{DATASETS['windfarms']}.json").mock(return_value=httpx.Response(200, json=(
        windfarms if windfarms is not None else [
            {"comarca": "Segarra", "estat": "En servei", "mw": "10", "n": "2"},
            {"comarca": "Segarra", "estat": "Autoritzat", "mw": "5", "n": "1"},
            {"comarca": "Segarra", "estat": "En tramitació", "mw": "3", "n": "1"},
            {"comarca": "Segarra", "estat": "Desistit", "mw": "99", "n": "9"},
        ])))
    respx.get(f"{BASE}/{DATASETS['solarplants']}.json").mock(return_value=httpx.Response(200, json=(
        plants if plants is not None else [{"comarca": "Urgell", "estat": "En servei", "mw": "2", "n": "1"}])))
    respx.get(f"{BASE}/{DATASETS['selfconsumption']}.json").mock(return_value=httpx.Response(200, json=(
        selfcons if selfcons is not None else [{"comarca": "Noguera", "n": "40"}])))


def _row(session, source, zone, tech, status):
    return session.query(InstalledCapacity).filter_by(
        source=source, zone_code=zone, tech=tech, status=status).one()


@respx.mock
def test_aggregates_registry_by_county_and_tech_for_the_latest_year(session, client):
    _mock_all()
    run_generalitat(session, client, sleep=lambda s: None)
    hydro = _row(session, "registry", "segria", "hydro", "in_service")
    assert hydro.power_kw == pytest.approx(1000.5) and hydro.ref_year == 2023
    assert _row(session, "registry", "segria", "solar", "in_service").power_kw == 250


@respx.mock
def test_wind_farms_split_in_service_vs_planned(session, client):
    _mock_all()
    run_generalitat(session, client, sleep=lambda s: None)
    assert _row(session, "windfarms", "segarra", "wind", "in_service").power_kw == 10_000
    planned = _row(session, "windfarms", "segarra", "wind", "planned")
    assert planned.power_kw == 8_000 and planned.n_items == 2  # Autoritzat + En tramitació
    assert session.query(InstalledCapacity).filter_by(source="windfarms").count() == 2  # Desistit s'ignora


@respx.mock
def test_self_consumption_stores_only_the_count(session, client):
    _mock_all()
    run_generalitat(session, client, sleep=lambda s: None)
    row = _row(session, "selfconsumption", "noguera", "solar", "in_service")
    assert row.n_items == 40 and row.power_kw is None


@respx.mock
def test_unknown_county_is_reported_not_silently_dropped(session, client):
    _mock_all(windfarms=[
        {"comarca": "Atlàntida", "estat": "En servei", "mw": "1", "n": "1"},
        {"comarca": "Segarra", "estat": "En servei", "mw": "10", "n": "2"},
    ])
    result = run_generalitat(session, client, sleep=lambda s: None)
    assert any("Atlàntida" in e for e in result.errors)
    assert _row(session, "windfarms", "segarra", "wind", "in_service").power_kw == 10_000


@respx.mock
def test_rerun_is_idempotent(session, client):
    _mock_all()
    run_generalitat(session, client, sleep=lambda s: None)
    first = session.query(InstalledCapacity).count()
    run_generalitat(session, client, sleep=lambda s: None)
    assert session.query(InstalledCapacity).count() == first > 0


@respx.mock
def test_one_dataset_down_keeps_the_others_and_is_reported(session, client):
    _mock_all()
    respx.get(f"{BASE}/{DATASETS['solarplants']}.json").mock(return_value=httpx.Response(503))
    result = run_generalitat(session, client, sleep=lambda s: None)
    assert any("solarplants" in e for e in result.errors)
    assert session.query(InstalledCapacity).filter_by(source="windfarms").count() == 2


@respx.mock
def test_all_datasets_down_raises_external_error(session, client):
    from app.clients.http import ExternalSourceError
    for name in DATASETS.values():
        respx.get(f"{BASE}/{name}.json").mock(return_value=httpx.Response(503))
    with pytest.raises(ExternalSourceError):
        run_generalitat(session, client, sleep=lambda s: None)
    assert session.query(InstalledCapacity).count() == 0
