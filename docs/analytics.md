# Analytics: data model, formulas and how to read each metric

WattPerWeather combines two independent public sources per county (comarca):

| Source | What we take | Stored in |
|---|---|---|
| **Open-Meteo** (archive, forecast, flood APIs) | daily radiation, sunshine, wind, precipitation, snowfall at one point per county; daily river discharge at 2–6 sampling points per county | `weather_daily`, `river_discharge_daily` |
| **ICAEN open data** (Generalitat portal, Socrata) | wind farms and solar plants (per project and municipality); self-consumption register and production-plant register aggregated per county, technology and year | `energy_projects`, `capacity_aggregates` |

Catalonia has **43 counties** since the Lluçanès was created in 2023 (the follow-up
document said 42; the official boundaries dataset and every ICAEN dataset already
use 43).

## Data model

```
counties (code PK, name, capital, area_km2, lat, lon)
   │1
   ├──< weather_daily        (county_code, date) PK · radiation_mj_m2, sunshine_hours, wind_mean_kmh,
   │                           wind_max_kmh, precipitation_mm, snowfall_cm, is_forecast
   ├──< river_discharge_daily (county_code, date) PK · discharge_max_m3s, discharge_mean_m3s, points, is_forecast
   ├──< energy_projects      (dataset, project_id, municipality_code) PK · technology, capacity_mw,
   │                           total_capacity_mw, status, status_raw, holder
   ├──< capacity_aggregates  (dataset, county_code, technology, year) PK · capacity_mw, installations
   └──< favorite_counties    (user_id, county_code) PK · note, alert_metric, alert_threshold
users (id PK, email UNIQUE, password_hash, role, is_active, deleted_at, …) ──< refresh_tokens (jti PK, family_id, expires_at, revoked_at)
etl_runs (id PK, source, request_key UNIQUE, status, fetched, stored, errors, error_message, details JSON)
request_log (id, ts, method, path, status, duration_ms, user_id, request_id)
```

Every natural key is a primary key or unique constraint, and every ETL writes with
`INSERT … ON CONFLICT DO UPDATE`: running an ETL twice updates the same rows (idempotency).

## Cleaning decisions

* **Wind farms / solar plants**: a project spanning several municipalities appears
  once per municipality; depending on its status the total power is repeated on
  every row or written only on the first one (0 on the others). We take the
  largest value as the project total and share it by each municipality's turbines
  (`aerogeneradors_al_municipi`) or hectares (`superf_cie_al_municipi_ha`) over
  the project's sum. Farms in service have no
  application number, so their name is used as identifier.
* **Status mapping**: `En servei → in_service`, `En tramitació → in_process`,
  `Autoritzat/Aprovat → authorised`, `No autoritzat → rejected`, `Desistit → withdrawn`.
* **Self-consumption register** (~143,000 rows) is aggregated on the server with
  SoQL (`GROUP BY county, technology, use, year`): only ~2,000 rows travel. The
  register mixes units (some powers are typed in W instead of kW: there are
  14,000 "homes" of 100–1,000 kW). A power above the plausible maximum of its use
  (100 kW for homes, 1 MW otherwise; 3,182 entries
  above 1 MW average ~4 MW, which is implausible for self-consumption) is not trusted; the installation is counted
  and its power is imputed with the mean plausible power of that use. The number
  of imputed installations is saved in the ETL run details.
* **Hydropower** comes from the register of production plants, which ends in 2023
  (yearly snapshot). We use the last year; hydro plants change very little.
* **River discharge** (GloFAS, 5 km grid) at a single point often misses the
  main river, so we sample 2–6 interior points per county and keep the **largest**
  flow each day as the county's main-river flow.

## Formulas

Period: `date_from`–`date_to` (default: the last 365 days ending yesterday). Forecast
days are never used in scores.

**Resource** (mean over the days of the period):

| Technology | Resource | Unit |
|---|---|---|
| solar | mean daily shortwave radiation | MJ/m²/day |
| wind | wind power density at 10 m: `½ · ρ · mean(v³)`, ρ = 1.225 kg/m³, v in m/s | W/m² |
| hydro | mean daily discharge of the main river | m³/s |

The cube in the wind formula matters: the energy in the wind grows with v³, so a
county with some very windy days beats one with a steady breeze of the same mean.

**Potential** (0–1): min–max normalisation across the counties with data,
`(x − min) / (max − min)`. Hydro uses `log(1 + Q)` first, because river flows span
four orders of magnitude (0.1 to 200 m³/s) and a linear scale would make every
county but the Ebre ones 0.

**Installed density** = installed MW / county area (km²), so big and small
counties are comparable.

| Technology | Installed MW in service |
|---|---|
| solar | self-consumption register (all years) + solar plants with status *in service* |
| wind | wind farms with status *in service* |
| hydro | production register, last year (2023) |

**Saturation** (0–1) = density / 90th percentile of the densities above zero, clamped to 1. The percentile (not the maximum) keeps one extreme county from making all the others look empty.

**Opportunity** (0–1) = `potential × (1 − saturation)`. It is high only when the
resource is good **and** little is built yet; it is low when the resource is poor
or the county is already crowded. `technology=all` is the mean of the three.

**Correlation** (`/analytics/potential-vs-installed`): Pearson *r* between
potential and installed density across counties. *r* near +1: capacity is built
where the resource is best; near 0: placement ignores the resource (grid, land,
demand and permits weigh more); negative: more capacity where the resource is worse.

**Pipeline verdicts** (`/analytics/pipeline`): `well_placed` (potential ≥ 0.5 and
projects in process), `untapped` (potential ≥ 0.5, none), `weak_resource`
(potential < 0.5 but projects in process), `none`. `mw_weighted_potential` is the
mean potential of the counties weighted by their pipeline MW (1 = all MW in the best county).

## Missing data

Every analytical response has a `data_quality` block:

```json
"data_quality": {
  "complete": false,
  "warnings": ["icaen: data is 80.5 h old (source may be down); serving stored data"],
  "sources": {"openmeteo": {"last_successful_run": "…", "age_hours": 2.1, "stale": false, "last_error": null}},
  "coverage": {"weather": {"expected_days": 365, "available_from": "…", "available_to": "…",
                           "counties_without_data": [], "counties_below_90pct": [], "complete": true},
               "installations": {"production_register_last_year": 2023, "has_projects": true}},
  "notes": ["Hydropower capacity comes from the register of production plants, which ends in 2023.", "…"]
}
```

A county without data gets `null` scores (never 0) and is named in
`counties_without_data`. Weekly / monthly series return `days` per bucket, so an
incomplete month is visible.

## Limitations (to be honest about)

* Scores are relative to Catalonia, not absolute yields, and ignore costs, land,
  protected areas and grid connections: a guide, not an investment study.
* Wind at 10 m under-estimates hub-height (100 m) wind; it is used only to compare counties.
* One weather point per county hides the variability of large mountain counties.
* Solar capacity may be slightly low for large plants commissioned after 2023
  that are in neither the self-consumption register nor the plant list.
