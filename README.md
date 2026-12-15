# WattPerWeather

Web and API that show, for each of the 43 counties of Catalonia, where it pays off most to build **solar, wind or small hydro** power.
It crosses two public APIs: **Open-Meteo** (sun, wind, rain, snow and river discharge) and the **open data of the Generalitat de Catalunya** (ICAEN: installed capacity and projects).

Project 2 of Distributed Computing (University of Lleida, 2026-27).

## Run it

```bash
cp .env.example .env        # change the values; never commit the .env
docker compose up --build   # API on :8000 (docs at /docs), web on :8080
```

Load the data (it takes a few seconds):

```bash
curl -X POST localhost:8000/etl/openmeteo/run
curl -X POST localhost:8000/etl/generalitat/run
curl localhost:8000/etl/openmeteo/results
```

Then, for example:

```bash
curl "localhost:8000/analytics/opportunity-ranking?date=$(date +%F)&tech=solar"
```

## Tests

```bash
python3 -m venv .venv && .venv/bin/pip install -r api/requirements.txt
.venv/bin/pytest api -q
```

The tests never call the public APIs: they are mocked.

## Structure

| Path | What |
|---|---|
| `api/app/data/` | The 43 counties and the river points |
| `api/app/etl/` | One ETL per source, runner, scheduler |
| `api/app/analytics/` | Indices, queries and result cache |
| `api/app/routers/` | `/etl/*` and `/analytics/*` endpoints |
| `web/` | Frontend |
| `loadtests/` | Locust load test and results |
| `docs/` | Team guide, failure scenario for the demo, implementation plan |

## How it behaves

- **Idempotent ETLs**: running one twice never creates duplicates. Every run is logged in the database.
- **Resilience**: external calls have a timeout and are retried with exponential backoff (not for 4xx errors). If a source is down, the API keeps serving the stored data and says how old it is (`data_quality`). See `docs/DEMO-fallada.md`.
- **Honest data**: every analytical answer includes a `data_quality` block saying what is missing and how recent each source is. The Generalitat registry used for hydro and part of the solar capacity ends in 2023.

## Status

Data, ETLs, analytics, load test and API docs are done. Authentication, `/health` and the web are in progress. See `docs/EQUIP-dijous.md`.
