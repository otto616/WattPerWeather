"""ETL de les dades obertes de la Generalitat (ICAEN): capacitat instal·lada i projectes.

Una font per tecnologia, la més fresca que hi ha:
- hidràulica i fotovoltaica: registre de producció (arriba al 2023),
- eòlica: parcs eòlics (amb estat),
- solar: plantes solars (amb estat) i autoconsum (només el nombre d'instal·lacions,
  perquè les unitats de la potència d'autoconsum no estan verificades).
"""
import logging
import time
from collections.abc import Callable

import httpx
from sqlalchemy.orm import Session

from app.clients.http import ExternalSourceError, get_json
from app.data.zones import zone_code_for
from app.db.models import InstalledCapacity
from app.etl.result import EtlResult
from app.etl.upsert import upsert

log = logging.getLogger("wpw.etl.generalitat")

BASE = "https://analisi.transparenciacatalunya.cat/resource"
DATASETS = {
    "registry": "arbg-m6sq",
    "windfarms": "dh5g-4nit",
    "solarplants": "ggx8-jkp4",
    "selfconsumption": "2b4s-skfm",
}
_REGISTRY_TECH = {"Fotovoltaica": "solar", "Hidroelèctrica": "hydro"}
_PROJECT_STATUS = {
    "En servei": "in_service",
    "Autoritzat": "planned",
    "Aprovat": "planned",
    "En tramitació": "planned",
}  # "Desistit" i "No autoritzat" s'ignoren
_KEY = ["source", "zone_code", "tech", "status", "ref_year"]


def _query(client, dataset: str, sleep: Callable, **soql) -> list[dict]:
    params = {f"${k}": v for k, v in soql.items()}
    return get_json(client, f"{BASE}/{DATASETS[dataset]}.json", params, sleep=sleep)


class _Collector:
    """Agrega files per clau (cal, perquè un upsert no pot repetir la mateixa clau)."""

    def __init__(self, source: str, result: EtlResult):
        self.source, self.result = source, result
        self.rows: dict[tuple, dict] = {}
        self._unknown: set[str] = set()

    def add(self, county: str, tech: str, status: str, *, ref_year=0, power_kw=None, n_items=None):
        zone = zone_code_for(county or "")
        if zone is None:
            if county not in self._unknown:
                self._unknown.add(county)
                self.result.errors.append(f"{self.source}: unknown county {county!r}")
            return
        key = (self.source, zone, tech, status, ref_year)
        row = self.rows.setdefault(key, {
            "source": self.source, "zone_code": zone, "tech": tech, "status": status,
            "ref_year": ref_year, "power_kw": None, "n_items": None})
        if power_kw is not None:
            row["power_kw"] = (row["power_kw"] or 0.0) + power_kw
        if n_items is not None:
            row["n_items"] = (row["n_items"] or 0) + n_items


def _load_registry(client, sleep, result: EtlResult) -> list[dict]:
    year = int(_query(client, "registry", sleep, select="max(any) as y")[0]["y"])
    data = _query(
        client, "registry", sleep,
        select="comarca,tecnologia,sum(pot_ncia_kw) as kw",
        where=f"any = {year} AND tecnologia in('Fotovoltaica','Hidroelèctrica')",
        group="comarca,tecnologia", limit="5000")
    result.fetched += len(data)
    out = _Collector("registry", result)
    for r in data:
        out.add(r["comarca"], _REGISTRY_TECH[r["tecnologia"]], "in_service",
                ref_year=year, power_kw=float(r["kw"]))
    return list(out.rows.values())


def _load_projects(dataset: str, tech: str, client, sleep, result: EtlResult) -> list[dict]:
    data = _query(client, dataset, sleep, select="comarca,estat,sum(pot_ncia_mw) as mw,count(*) as n",
                  group="comarca,estat", limit="5000")
    result.fetched += len(data)
    out = _Collector(dataset, result)
    for r in data:
        status = _PROJECT_STATUS.get(r["estat"])
        if status:
            out.add(r["comarca"], tech, status, power_kw=float(r["mw"]) * 1000, n_items=int(r["n"]))
    return list(out.rows.values())


def _load_selfconsumption(client, sleep, result: EtlResult) -> list[dict]:
    data = _query(client, "selfconsumption", sleep, select="comarca,count(*) as n",
                  where="tecnologia = 'Fotovoltaica'", group="comarca", limit="5000")
    result.fetched += len(data)
    out = _Collector("selfconsumption", result)
    for r in data:
        out.add(r["comarca"], "solar", "in_service", n_items=int(r["n"]))
    return list(out.rows.values())


def run_generalitat(session: Session, client: httpx.Client, *, sleep: Callable = time.sleep) -> EtlResult:
    """Un conjunt caigut es registra i la resta es desa; si cauen tots, llança error."""
    result = EtlResult()
    loaders = {
        "registry": lambda: _load_registry(client, sleep, result),
        "windfarms": lambda: _load_projects("windfarms", "wind", client, sleep, result),
        "solarplants": lambda: _load_projects("solarplants", "solar", client, sleep, result),
        "selfconsumption": lambda: _load_selfconsumption(client, sleep, result),
    }
    failed = 0
    for name, load in loaders.items():
        try:
            rows = load()
        except ExternalSourceError as exc:
            failed += 1
            result.errors.append(f"{name}: {exc}")
            log.warning("dataset %s not loaded: %s", name, exc)
            continue
        result.stored += upsert(session, InstalledCapacity, rows, _KEY)
        session.commit()
    if failed == len(loaders):
        raise ExternalSourceError("; ".join(result.errors))
    return result
