"""ETL for the Generalitat open-data portal, ICAEN datasets (source 2).

Socrata (SODA 2.1) API on analisi.transparenciacatalunya.cat, no registration
needed. Without an app token the portal throttles by IP; with one
(``SOCRATA_APP_TOKEN``) the limits are much higher. Data is published under
the Generalitat open-data licence, which allows reuse crediting the source
(ICAEN).

Datasets and what is stored:

* ``dh5g-4nit`` wind farms: every project, with its share per municipality.
* ``ggx8-jkp4`` solar plants: every project, with its share per municipality.
* ``2b4s-skfm`` self-consumption register (~143k rows): aggregated on the
  server with SoQL per county, technology and start year, so only ~2k rows
  travel and are stored.
  Since 20 Dec 2026 the portal answers 403 for this dataset ("You must be logged
  in"). If it cannot be read and the database has none of it (a fresh install),
  the step loads ``data/self_consumption_snapshot.json``, the aggregates of the
  last successful download, and says so in the run; the step still counts as
  failed, so the run stays ``partial`` and the error remains visible.
* ``arbg-m6sq`` register of production plants (~250k rows, ends in 2023):
  aggregated per county, technology and year; it is the only source that
  covers hydropower.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from sqlalchemy import delete, func, select, tuple_

from wpw.core.counties import code_for
from wpw.core.db import session_scope, upsert, utcnow
from wpw.core.models import CapacityAggregate, EnergyProject
from wpw.ingestion.etl.base import BaseEtl, RunContext
from wpw.ingestion.http_client import ResilientClient

logger = logging.getLogger(__name__)

BASE_URL = "https://analisi.transparenciacatalunya.cat/resource"
WIND_FARMS = "dh5g-4nit"
SOLAR_PLANTS = "ggx8-jkp4"
SELF_CONSUMPTION = "2b4s-skfm"
PRODUCTION_REGISTER = "arbg-m6sq"
PAGE_SIZE = 1000
SELF_CONSUMPTION_SNAPSHOT = Path(__file__).parent / "data" / "self_consumption_snapshot.json"

STATUS_MAP = {
    "en servei": "in_service",
    "en tramitació": "in_process",
    "autoritzat": "authorised",
    "aprovat": "authorised",
    "no autoritzat": "rejected",
    "desistit": "withdrawn",
    "arxivat": "withdrawn",
}
TECHNOLOGY_MAP = {
    "fotovoltaica": "solar",
    "eòlica": "wind",
    "eòlica terrestre": "wind",
    "hidroelèctrica": "hydro",
}
# The self-consumption register mixes units (some powers are typed in W instead
# of kW: e.g. 14,000 "homes" of 100-1,000 kW). A power above the plausible
# maximum of its use type is not trusted: the installation is kept in the
# count and its power is imputed with the mean plausible power of that use type
# in Catalonia. The number of imputed installations is stored in the run details.
PLAUSIBLE_MAX_KW = {"Residencial": 100}
DEFAULT_MAX_KW = 1000


def _float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


class IcaenEtl(BaseEtl):
    source = "icaen"

    def __init__(self, client: ResilientClient):
        self.client = client

    def _query(self, dataset: str, params: dict) -> list[dict]:
        """Read every page of a SoQL query."""
        rows, offset = [], 0
        while True:
            page = self.client.get_json(f"{BASE_URL}/{dataset}.json",
                                        {**params, "$limit": PAGE_SIZE, "$offset": offset})
            rows.extend(page)
            if len(page) < PAGE_SIZE:
                return rows
            offset += PAGE_SIZE

    # ------------------------------------------------------------- projects
    def _projects(self, ctx: RunContext, step: str, dataset: str, technology: str, part_field: str) -> None:
        """Load wind farms or solar plants, one row per project and municipality.

        A project spanning several municipalities is listed once per municipality.
        Depending on its status, the total power is repeated on every row or written
        only on the first one (the others say 0). So the total is the largest value
        among the project's rows, and it is shared out by each municipality's part
        (turbines or hectares) over the sum of parts.
        """
        raw = self._query(dataset, {"$order": ":id"})
        ctx.progress(f"{step}: {len(raw)} rows downloaded", fetched=len(raw), step=step)
        projects: dict[str, list[dict]] = {}
        skipped = 0
        for item in raw:
            # Projects in service carry no application number: their name identifies them.
            project_id = item.get("sol_licitud") or (f"name:{item['nom'].strip().lower()}" if item.get("nom") else None)
            if not project_id:
                skipped += 1
                continue
            projects.setdefault(project_id[:60], []).append(item)

        now, rows = utcnow(), {}
        for project_id, items in projects.items():
            total = max(_float(i.get("pot_ncia_mw")) for i in items)
            parts = [max(_float(i.get(part_field)), 0.0) for i in items]
            denominator = sum(parts)
            for item, part in zip(items, parts):
                county = code_for(item.get("comarca"), item.get("codi_comarca"))
                if county is None or total <= 0:
                    skipped += 1  # outside Catalonia, unknown county or no power
                    continue
                share = part / denominator if denominator > 0 else 1 / len(items)
                key = (project_id, (item.get("codi_municipi") or "000000")[:6])
                rows[key] = {
                    "dataset": step,
                    "project_id": project_id,
                    "municipality_code": key[1],
                    "name": (item.get("nom") or "")[:200],
                    "technology": technology,
                    "county_code": county,
                    "municipality": (item.get("municipi") or "")[:120],
                    "capacity_mw": round(total * share, 3),
                    "total_capacity_mw": total,
                    "status": STATUS_MAP.get((item.get("estat") or "").strip().lower(), "other"),
                    "status_raw": (item.get("estat") or "")[:60],
                    "holder": (item.get("sol_licitant") or "")[:200],
                    "updated_at": now,
                }
        if not rows:
            raise ValueError(f"{dataset} returned no usable rows; stored data kept unchanged")
        with session_scope() as session:
            stored = upsert(session, EnergyProject, list(rows.values()),
                            ["dataset", "project_id", "municipality_code"])
            # Full refresh: projects that left the dataset are removed.
            session.execute(
                delete(EnergyProject).where(
                    EnergyProject.dataset == step,
                    tuple_(EnergyProject.project_id, EnergyProject.municipality_code).not_in(list(rows)),
                )
            )
        ctx.steps[step]["skipped"] = skipped
        ctx.progress(f"{step}: {stored} projects stored", stored=stored, step=step)

    # ----------------------------------------------------------- aggregates
    def _store_aggregates(self, ctx: RunContext, step: str, totals: dict) -> None:
        now = utcnow()
        rows = [
            {"dataset": step, "county_code": county, "technology": tech, "year": year,
             "capacity_mw": round(kw / 1000, 4), "installations": count, "updated_at": now}
            for (county, tech, year), (kw, count) in totals.items()
        ]
        with session_scope() as session:
            stored = upsert(session, CapacityAggregate, rows, ["dataset", "county_code", "technology", "year"])
        ctx.progress(f"{step}: {stored} aggregates stored", stored=stored, step=step)

    def self_consumption(self, ctx: RunContext) -> None:
        step = "self_consumption"
        select = ("codi_ine_comarca, comarca, tecnologia, tipus_us, "
                  "date_extract_y(data_de_posada_en_servei) AS year, sum(pot_ncia) AS kw, count(*) AS n")
        group = "codi_ine_comarca, comarca, tecnologia, tipus_us, year"
        technologies = "tecnologia in ('Fotovoltaica', 'Eòlica Terrestre', 'Hidroelèctrica')"
        plausible = " OR ".join(
            [f"(tipus_us = '{use}' AND pot_ncia <= {cap})" for use, cap in PLAUSIBLE_MAX_KW.items()]
            + [f"(tipus_us not in ({', '.join(repr(u) for u in PLAUSIBLE_MAX_KW)}) AND pot_ncia <= {DEFAULT_MAX_KW})"])
        good = self._query(SELF_CONSUMPTION, {"$select": select, "$group": group,
                                              "$where": f"{technologies} AND ({plausible})"})
        bad = self._query(SELF_CONSUMPTION, {"$select": select, "$group": group,
                                             "$where": f"{technologies} AND NOT ({plausible})"})
        ctx.progress(f"{step}: {len(good) + len(bad)} groups downloaded", fetched=len(good) + len(bad), step=step)

        # Mean plausible power per (technology, use type), used for imputation.
        sums: dict[tuple, list] = {}
        for item in good:
            entry = sums.setdefault((item.get("tecnologia"), item.get("tipus_us")), [0.0, 0])
            entry[0] += _float(item.get("kw"))
            entry[1] += int(_float(item.get("n")))
        mean_kw = {k: kw / n for k, (kw, n) in sums.items() if n}

        totals: dict[tuple, list] = {}
        imputed = 0
        for rows, trusted in ((good, True), (bad, False)):
            for item in rows:
                county = code_for(item.get("comarca"), item.get("codi_ine_comarca"))
                tech = TECHNOLOGY_MAP.get((item.get("tecnologia") or "").lower())
                if county is None or tech is None:
                    continue
                count = int(_float(item.get("n")))
                if trusted:
                    kw = _float(item.get("kw"))
                else:
                    kw = count * mean_kw.get((item.get("tecnologia"), item.get("tipus_us")), 0.0)
                    imputed += count
                entry = totals.setdefault((county, tech, int(_float(item.get("year"), 0))), [0.0, 0])
                entry[0] += kw
                entry[1] += count
        ctx.steps[step]["imputed_installations"] = imputed
        self._store_aggregates(ctx, step, totals)

    def load_self_consumption_snapshot(self, ctx: RunContext) -> int:
        """Fallback when the self-consumption dataset cannot be read: on a database without any
        self-consumption data, load the bundled aggregates of the last good download. A database
        that already has the data keeps it untouched (stale, but its own)."""
        step = "self_consumption"
        with session_scope() as session:
            existing = session.scalar(select(func.count()).select_from(CapacityAggregate)
                                      .where(CapacityAggregate.dataset == step))
        if existing:
            ctx.steps[step]["fallback"] = f"kept the {existing} aggregates already stored"
            return 0
        try:
            snapshot = json.loads(SELF_CONSUMPTION_SNAPSHOT.read_text(encoding="utf-8"))
            rows = [{"dataset": step, **row, "updated_at": utcnow()} for row in snapshot["rows"]]
            with session_scope() as session:
                stored = upsert(session, CapacityAggregate, rows, ["dataset", "county_code", "technology", "year"])
        except Exception:
            logger.exception("could not load the self-consumption snapshot")
            return 0
        ctx.steps[step]["fallback"] = f"loaded the snapshot of {snapshot['captured_at']} ({stored} aggregates)"
        ctx.progress(f"{step}: dataset unavailable, snapshot of {snapshot['captured_at']} loaded",
                     stored=stored, step=step)
        logger.warning("self-consumption snapshot loaded",
                       extra={"captured_at": snapshot["captured_at"], "rows": stored})
        return stored

    def production_register(self, ctx: RunContext) -> None:
        step = "production_register"
        raw = self._query(PRODUCTION_REGISTER, {
            "$select": "comarca, tecnologia, any, sum(pot_ncia_kw) AS kw, count(*) AS n",
            "$group": "comarca, tecnologia, any",
            "$where": "tecnologia in ('Fotovoltaica', 'Eòlica', 'Hidroelèctrica')",
        })
        ctx.progress(f"{step}: {len(raw)} groups downloaded", fetched=len(raw), step=step)
        totals = {}
        for item in raw:
            county = code_for(item.get("comarca"))
            tech = TECHNOLOGY_MAP.get((item.get("tecnologia") or "").lower())
            year = int(_float(item.get("any"), 0))
            if county and tech and year:
                totals[(county, tech, year)] = [_float(item.get("kw")), int(_float(item.get("n")))]
        self._store_aggregates(ctx, step, totals)

    def run(self, ctx: RunContext) -> None:
        with ctx.step("wind_farms"):
            self._projects(ctx, "wind_farms", WIND_FARMS, "wind", "aerogeneradors_al_municipi")
        with ctx.step("solar_plants"):
            self._projects(ctx, "solar_plants", SOLAR_PLANTS, "solar", "superf_cie_al_municipi_ha")
        with ctx.step("self_consumption"):
            try:
                self.self_consumption(ctx)
            except Exception:
                self.load_self_consumption_snapshot(ctx)
                raise  # the step is still reported as failed
        with ctx.step("production_register"):
            self.production_register(ctx)
