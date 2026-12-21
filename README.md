# WattPerWeather

**Where is it worth building solar panels, wind turbines or small hydropower plants in Catalonia?**

WattPerWeather combines, for each of the 43 counties (comarques) of Catalonia, the
**weather** (sun, wind, rain, snow and river flow, from [Open-Meteo](https://open-meteo.com/))
with the **energy plants that already exist or are planned** (open data of the
Catalan Energy Institute, [ICAEN](https://analisi.transparenciacatalunya.cat/)).
A county with plenty of sun and few panels is an opportunity; one with plenty of
sun and many panels is already crowded.

Distributed Computing – Project 2 (Web Services), Universitat de Lleida, 2026-27.
Authors: Otto Biel Ródenas and Unai Celaya Balaguer.

* Secured REST API (FastAPI, JWT access + refresh tokens, roles user/admin)
* Ingestion service with one ETL per source, scheduled and on demand, behind an internal **gRPC** service (Module E)
* 7 analytical endpoints, 5 of them combining both sources, each reporting how complete and how old its data is
* Web UI in Catalan: draggable isometric atlas of Catalonia, rankings, overlay charts, county pages, followed counties with alerts; admin panel for users, ETL runs (live progress), raw data, usage and source health
* Resilience: timeouts, retries with exponential backoff, rate limiting, circuit breaker, graceful degradation, `GET /health`
* Structured JSON logs with request ids, 77 automated tests at three levels, Locust load test, CI

## Quick start (one command)

Requirements: Docker with Compose v2.

```bash
git clone https://github.com/otto616/WattPerWeather.git && cd WattPerWeather
./start.sh
```

`start.sh` creates `.env` from `.env.example` with random secrets the first time
(and prints the admin password), then runs `docker compose up --build -d`.
Equivalent manual steps: `cp .env.example .env`, edit the secrets, `docker compose up --build`.

| What | Where |
|---|---|
| Web app | http://localhost:8080 (change `WEB_PORT` in `.env` if 8080 is busy) |
| API + interactive OpenAPI docs | http://localhost:8000/docs (works offline; also `/openapi.json`) |
| Administrator | `ADMIN_EMAIL` / `ADMIN_PASSWORD` from `.env` |

On start-up the ingestion service runs both ETLs (ICAEN takes a few seconds;
Open-Meteo backfills two years for 43 counties in a few minutes while respecting
the API's rate limit), then every 6 h (Open-Meteo) and 24 h (ICAEN).

Useful commands:

```bash
docker compose logs -f api ingestion          # JSON logs
docker compose stop ingestion                 # failure scenario: platform keeps serving stored data
docker compose start ingestion
docker compose down                           # stop (add -v to delete the database)
```

## Repository layout

```
proto/wpw_proto/ingestion/v1/ingestion.proto   gRPC contract (versioned; code generated at build time)
backend/wpw/core/        settings, JSON logging, database, models, county reference data
backend/wpw/ingestion/   resilient HTTP client, ETLs (openmeteo, icaen), run manager, gRPC server, scheduler
backend/wpw/api/         FastAPI app: routers, security, gRPC client, analytics service, cache, middleware
backend/tests/           pytest suite (SQLite or PostgreSQL; external APIs mocked; real gRPC in test_integration_grpc)
web/                     nginx + static single-page app (vanilla JS, SVG map and charts of its own)
loadtest/                Locust scenarios, runner and results
scripts/                 county reference data, relief and 3D terrain builders, gRPC code generation, smoke test
docs/                    architecture, analytics formulas, API guide, failure demo, load test, AI usage
entrega/                 final report (PDF and Word) and presentation slides (PDF)
```

## Example API calls

```bash
API=http://localhost:8000

# Register and log in
curl -s -X POST $API/auth/register -H 'Content-Type: application/json' \
     -d '{"email":"anna@example.com","password":"Sunny2026x","full_name":"Anna"}'
TOKEN=$(curl -s -X POST $API/auth/login -H 'Content-Type: application/json' \
     -d '{"email":"anna@example.com","password":"Sunny2026x"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')

# Analytics
curl -s "$API/analytics/opportunity-ranking?technology=solar&limit=5" -H "Authorization: Bearer $TOKEN"
curl -s "$API/analytics/potential-vs-installed?technology=wind&date_from=2025-01-01&date_to=2025-12-31" -H "Authorization: Bearer $TOKEN"
curl -s "$API/analytics/counties/33/weather?granularity=month" -H "Authorization: Bearer $TOKEN"
curl -s "$API/analytics/pipeline?technology=wind" -H "Authorization: Bearer $TOKEN"
curl -s "$API/analytics/summary" -H "Authorization: Bearer $TOKEN"

# Admin: run an ETL (idempotent with the same key), follow it, see its history
curl -s -X POST $API/etl/icaen/run -H "Authorization: Bearer $ADMIN_TOKEN" -H 'Idempotency-Key: demo-001'
curl -N $API/etl/runs/<run_id>/events -H "Authorization: Bearer $ADMIN_TOKEN"     # live progress (SSE)
curl -s "$API/etl/icaen/history?page=1&limit=10" -H "Authorization: Bearer $ADMIN_TOKEN"

# Health of the database, the ingestion service and every source
curl -s $API/health
```

Every error has the same shape:

```json
{"error": {"code": "validation_error", "message": "Invalid request parameters",
           "details": [{"field": "technology", "location": "query", "message": "Input should be 'solar', 'wind', 'hydro' or 'all'"}],
           "request_id": "1b9d6bcd-bbfd-4b2d-9b5d-ab8dfbbd4bed"}}
```

Failure scenarios for the demo: [docs/failure-demo.md](docs/failure-demo.md).

See [docs/api.md](docs/api.md) for the endpoint list and authentication flow,
[docs/analytics.md](docs/analytics.md) for the formulas and how to read each metric
and [docs/architecture.md](docs/architecture.md) for the design decisions.

## Endpoints

| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register` · `POST /auth/login` · `POST /auth/refresh` · `POST /auth/logout` |
| Users | `GET /users` (admin) · `GET/PUT/DELETE /users/{id}` (own or admin) · `PUT /users/{id}/role` (admin) |
| Me | `GET /me/favorites` · `PUT/DELETE /me/favorites/{county}` |
| Analytics | `GET /analytics/weather/ranking` · `GET /analytics/counties/{code}/weather` (Open-Meteo only) · `GET /analytics/potential-vs-installed` · `GET /analytics/opportunity-ranking` · `GET /analytics/pipeline` · `GET /analytics/summary` · `GET /analytics/counties/{code}/profile` (both sources) |
| ETL (admin) | `POST /etl/{source}/run` · `GET /etl/{source}/results` · `GET /etl/{source}/history` · `GET /etl/runs/{id}` · `GET /etl/runs/{id}/events` |
| Admin | `GET /admin/raw/{dataset}` · `GET /admin/usage` |
| Other | `GET /counties` · `GET /health` |

## Tests

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r backend/requirements-dev.txt
PYTHON=.venv/bin/python scripts/gen_proto.sh
cd backend && ../.venv/bin/python -m pytest
```

The suite (77 tests) covers authentication and roles, both ETLs with the external APIs
mocked (normalisation, idempotency, partial failures, the self-consumption snapshot
fallback), the resilient HTTP client (retries, backoff, no retry on 4xx, circuit breaker),
the analytical endpoints, graceful degradation when the ingestion service is down, CORS,
log masking, 23 odd requests that must get a clear 4xx, and the REST API against a real
gRPC ingestion server.

Three levels, all run by GitHub Actions on every push (`.github/workflows/ci.yml`):

```bash
cd backend && pytest                                   # 1. in-memory SQLite (fast)
TEST_DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/wpw_test pytest   # 2. same suite on PostgreSQL
scripts/smoke.sh http://localhost:8080                  # 3. 22 checks against the running stack (no ETL started)
```

## Load test

```bash
# baseline without cache
ANALYTICS_CACHE_ENABLED=false USER_RATE_LIMIT_PER_MINUTE=1000000 docker compose up -d api
docker compose --profile loadtest run --rm -e LABEL=nocache locust
# with the analytics cache (the improvement)
ANALYTICS_CACHE_ENABLED=true USER_RATE_LIMIT_PER_MINUTE=1000000 docker compose up -d api
docker compose --profile loadtest run --rm -e LABEL=cache locust
# Module E: cost of the internal gRPC hop
docker compose --profile loadtest run --rm -e LABEL=grpc -e LOCUST_SCENARIO=grpc_hop -e LEVELS=10 locust
```

Each run is 10 and 50 users for 60 s; results (throughput, median, p95, error
rate) go to `loadtest/results/` and `loadtest/results/summary.md`. Our measured results,
the bottleneck analysis and the gRPC-hop cost are in [docs/loadtest.md](docs/loadtest.md).

## Configuration

All configuration comes from environment variables; `.env.example` is the template
and `.env` is never committed. See the comments in `.env.example`.

## Data sources and licences

* Open-Meteo — Historical Weather, Forecast and Flood APIs. Free for non-commercial
  use, no key, CC BY 4.0. Limit 600 calls/min, 5,000/h, 10,000/day (weighted).
* Generalitat de Catalunya open data portal (ICAEN datasets `dh5g-4nit`, `ggx8-jkp4`,
  `2b4s-skfm`, `arbg-m6sq`), no registration; reuse allowed citing the source.
* County boundaries: Generalitat dataset `aasi-gwnd` (built once by `scripts/build_counties.py`).
* Map tiles © OpenStreetMap contributors.

## Use of AI

Generative AI was used in this project and is declared in [docs/ai-usage.md](docs/ai-usage.md).
