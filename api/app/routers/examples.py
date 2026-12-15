"""Exemples de resposta per a OpenAPI (visibles a /docs)."""

DQ = {
    "complete": True,
    "missing": [],
    "sources": {"openmeteo": {"latest_day": "2026-12-21"}, "generalitat": {"latest_year": 2023}},
}
DQ_INCOMPLETE = {
    "complete": False,
    "missing": ["resource unavailable for 26 counties: alt-camp, alt-emporda, ..."],
    "sources": DQ["sources"],
}


def ok(example: dict, description: str = "Success", status: int = 200) -> dict:
    return {status: {"description": description, "content": {"application/json": {"example": example}}}}


RANKING = {"data": [
    {"zone": "val-d-aran", "name": "Val d'Aran", "tech": "solar", "index": 0.34},
    {"zone": "alta-ribagorca", "name": "Alta Ribagorça", "tech": "solar", "index": 0.33},
], "data_quality": DQ}

OPPORTUNITY = {"data": [
    {"zone": "noguera", "name": "Noguera", "tech": "solar", "resource_index": 0.34, "saturation": 0.05,
     "opportunity": 0.323},
    {"zone": "segria", "name": "Segrià", "tech": "solar", "resource_index": 0.34, "saturation": 1.0,
     "opportunity": 0.0},
], "data_quality": DQ}

PIPELINE = {"data": [
    {"zone": "segarra", "name": "Segarra", "tech": "wind", "planned_kw": 8000.0, "planned_n": 2,
     "in_service_kw": 10000.0, "resource_index": 0.07},
], "data_quality": DQ}

POTENTIAL = {"data": {
    "zone": "segria", "name": "Segrià", "tech": "solar", "resource_index": 0.34, "installed_kw": 20000.0,
    "area_km2": 1396.0, "kw_per_km2": 14.33, "saturation": 0.8}, "data_quality": DQ}

TIMESERIES = {"data": [{"day": "2026-12-14", "index": 0.31}, {"day": "2026-12-15", "index": 0.34}],
              "data_quality": DQ_INCOMPLETE | {"missing": ["no data for 1 of 3 days between 2026-12-13 and 2026-12-15"]}}

SUMMARY = {"data": {"date": "2026-12-15", "technologies": {
    "solar": {"best_opportunity": {"zone": "val-d-aran", "name": "Val d'Aran", "opportunity": 0.34},
              "most_saturated": {"zone": "valles-oriental", "name": "Vallès Oriental", "saturation": 1.0},
              "installed_kw_total": 1303000.0},
    "wind": {"best_opportunity": {"zone": "alt-camp", "name": "Alt Camp", "opportunity": 0.10},
             "most_saturated": {"zone": "terra-alta", "name": "Terra Alta", "saturation": 1.0},
             "installed_kw_total": 1376000.0},
    "hydro": {"best_opportunity": {"zone": "girones", "name": "Gironès", "opportunity": 0.96},
              "most_saturated": {"zone": "val-d-aran", "name": "Val d'Aran", "saturation": 1.0},
              "installed_kw_total": 2355000.0}}}, "data_quality": DQ}

RUN_STARTED = {"run_id": 7, "source": "openmeteo", "status": "running"}
RUN = {"id": 7, "source": "openmeteo", "status": "success", "started_at": "2026-12-15T18:07:37",
       "finished_at": "2026-12-15T18:07:40", "fetched": 2186, "stored": 2186, "error": None}
HISTORY = {"items": [RUN], "page": 1, "limit": 20, "total": 1}
