# Architecture

```
                         Docker Compose (one command: ./start.sh)
 ┌──────────┐  HTTPS   ┌─────────────┐  /api/* REST+JSON  ┌──────────────────┐   SQL   ┌────────────┐
 │ Browser  │ ───────▶ │ web (nginx) │ ─────────────────▶ │ api (FastAPI)    │ ──────▶ │ db         │
 │ user /   │          │ HTML/JS,    │   (same origin)    │ JWT · roles ·    │         │ PostgreSQL │
 │ admin    │          │ Leaflet,    │                    │ analytics ·      │         │ 16         │
 └──────────┘          │ SVG charts  │                    │ /health · /etl/* │         └────────────┘
                       └─────────────┘                    └────────┬─────────┘               ▲
          published: 8080 (web), 8000 (api)                        │ gRPC (internal network,   │ SQL
                                                                   │ shared secret, deadline)  │
                                                          ┌────────▼─────────┐               │
                                                          │ ingestion        │ ──────────────┘
                                                          │ gRPC server ·    │
                                                          │ ETLs · scheduler │
                                                          └────────┬─────────┘
                                                                   │ HTTPS: timeout, retries with
                                                                   │ backoff, rate limit, circuit breaker
                                              ┌────────────────────┴───────────────────┐
                                              ▼                                        ▼
                                Open-Meteo (archive, forecast,          Generalitat open data (ICAEN):
                                flood/GloFAS)                           wind farms, solar plants,
                                                                        self-consumption, production register
```

Networks: `backend` is `internal: true` (no route outside) and joins db, api and
ingestion; `egress` lets only the ingestion service reach the internet;
`frontend` joins web and api. The ingestion service and the database publish no ports.

## Main design decisions (and discarded alternatives)

| Decision | Why | Discarded |
|---|---|---|
| FastAPI + PostgreSQL | typed validation and OpenAPI for free; tables by county and date fit SQL; `ON CONFLICT` upserts give idempotency | MongoDB (no joins for cross-source analysis); Django (heavier) |
| One Python package, two processes (api, ingestion) | both share the data model; one image, two commands | two repositories (duplicated models) |
| Ingestion as a separate gRPC service (Module E) | ETLs scale and deploy independently; typed contract; server streaming for live progress | in-process background tasks (an ETL crash or a heavy run would share the API's process) |
| Shared database between api and ingestion | results/history stay readable when ingestion is down (graceful degradation) | API reading everything through gRPC (one more failure mode for plain reads) |
| ICAEN instead of REData | ICAEN has data per county; REData only for Catalonia/Spain and recent Catalan data was missing | REData (dropped after testing) |
| Server-side aggregation (SoQL) of the large registers | 143k / 250k rows become ~2k: less traffic, faster, within rate limits | downloading every row |
| Analytics computed on request + versioned in-memory cache | data changes only when an ETL finishes; cache key includes the last finished run | materialised views (more moving parts for 43 counties) |
| Usage statistics buffered and written in batches | no extra DB write per request | synchronous insert per request (measured bottleneck risk under load) |
| Vanilla JS, SVG map and charts of its own, behind nginx | no build step; same-origin `/api` proxy, so CORS is only for development | React SPA (build tooling, not needed for this size) |
| JWT access (15 min) + refresh (7 days) with rotation and reuse detection | short-lived access, revocable refresh | server sessions (stateful) |

## Request flow examples

**Manual ETL run**: admin → `POST /api/etl/icaen/run` (Idempotency-Key) → api checks JWT
and role → gRPC `StartRun(source, request_key)` with deadline 3 s and metadata
`x-internal-token`, `x-request-id` → ingestion inserts the run (unique key) and runs it
in a worker thread → `202 {run_id}`. The admin panel opens
`GET /api/etl/runs/{id}/events` (SSE) → api relays gRPC `WatchRun` stream events.

**Failure scenario (demo)**: `docker compose stop ingestion` → `/health` reports
`ingestion_service: unavailable`, status `degraded`; analytics, results and history
keep working from the database; `POST /etl/*/run` answers 503 with the common error
format; the web shows a "Degraded mode" banner. `docker compose start ingestion`
recovers; runs left half-way are closed as failed ("interrupted by a service restart").

## gRPC status → HTTP mapping (one place: `backend/wpw/api/grpc_client.py`)

| gRPC | HTTP | When |
|---|---|---|
| INVALID_ARGUMENT | 400 | bad source / key |
| NOT_FOUND | 404 | run or source not found |
| FAILED_PRECONDITION | 409 | a run of that source is already in progress |
| ALREADY_EXISTS | 409 | conflict |
| RESOURCE_EXHAUSTED | 429 | ingestion overloaded |
| UNAUTHENTICATED / PERMISSION_DENIED | 502 | the two services' secrets differ (our configuration bug) |
| UNAVAILABLE | 503 | ingestion service down |
| DEADLINE_EXCEEDED | 504 | ingestion too slow |
| anything else | 502 | unexpected ingestion error |
