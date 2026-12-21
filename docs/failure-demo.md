# Failure scenarios for the demo

The statement asks for a failure scenario in the demo. We have two; the platform must
keep answering from the stored data in both, and say how old that data is.

Load data first (run both ETLs once from the admin panel, or `POST /etl/openmeteo/run`
and `POST /etl/icaen/run`).

## A. The ingestion service goes down

```bash
docker compose stop ingestion
```

1. `GET /health` → `status: "degraded"`, `ingestion_service: unavailable`.
2. `GET /analytics/opportunity-ranking` and `GET /etl/icaen/history` still answer 200
   (they read the database). `data_quality.sources` tells how old the data is.
3. `POST /etl/icaen/run` answers `503` in the common error format. The web shows the
   "Degraded mode" banner.

Recover with `docker compose start ingestion`; runs left half-way are closed as failed.

## B. An external source stops answering

The ingestion service is up, but Open-Meteo and the Generalitat portal do not respond.

```bash
docker compose -f docker-compose.yml -f docker-compose.fail.yml up -d ingestion
```

1. Start an ETL from the admin panel (or `POST /etl/openmeteo/run`).
2. `GET /etl/openmeteo/results` → `status: "failed"` with the reason. The HTTP client
   retried with exponential backoff before giving up (timeout, 5xx and 429 are
   retried; other 4xx are not).
3. `GET /etl/openmeteo/history` keeps the failed run.
4. After a few consecutive failures the circuit breaker opens: further calls fail
   immediately instead of waiting, and `/health` shows the source with its last error.
5. Analytics still answer from stored data; `data_quality` warns that the source is stale.

Recover with `docker compose up -d --force-recreate ingestion` (the breaker starts closed).

## Rehearsal of 20 Dec 2026 (final code, real stack)

Run on the delivery machine against PostgreSQL with real data (both ETLs loaded the same day).
Figures: `informe/img/fig-06a-fallada-ingestio.png` (A) and `informe/img/fig-06b-fallada-font.png` (B).

### A. Ingestion service stopped

| Check | Result |
|---|---|
| `GET /health` | `status: "degraded"`, `ingestion_service: {"status": "unavailable"}`; database `up` |
| Web | banner "Mode degradat: el servei de càrrega no respon. Es mostren les dades desades, amb la seva antiguitat." |
| `GET /analytics/opportunity-ranking` | **200** in 24 ms, `data_quality` with the age of each source |
| `GET /etl/icaen/history` | **200** (read from the database) |
| `GET /etl/icaen/results` | **200**, `served_from: "database"` (the gRPC call failed, the API fell back) |
| `POST /etl/icaen/run` | **503** `service_unavailable` in the common error format, with `request_id` |
| Recovery (`docker compose start ingestion`) | `/health` back to `ok` **0.6 s** after the container started |

Side effect worth showing: a scheduled Open-Meteo run was in progress when the container stopped.
On restart the service closed it as `failed` with "interrupted by a service restart" instead of
leaving it `running` forever.

### B. External sources unreachable

| Check | Result |
|---|---|
| `POST /etl/icaen/run` | 202; the run ends **`failed` in 15.7 s** |
| Retries (ingestion log) | 4 attempts per dataset; waits of about 0.85 s, 1.1 s and 3.7 s (exponential backoff with jitter) |
| Circuit breaker | opened after the third dataset failed; the fourth (`production_register`) failed at once with "circuit open: source temporarily disabled" |
| `GET /health` | `status: "degraded"`, ICAEN `status: "failing"`, `circuit_state: "open"`, `last_error` with the reason |
| Web | banner "Mode degradat: ICAEN falla (circuit obert)"; the history keeps the failed run (4 errors) |
| `GET /analytics/summary` | **200** from stored data |
| Stored data | untouched: a failed run never deletes anything |
| Recovery | `docker compose up -d --force-recreate ingestion`; the breaker starts closed |

## A real failure we did not plan: the self-consumption dataset closed

Since 16 Dec 2026 the Generalitat portal answers **403 "You must be logged in to access this
resource"** for the self-consumption register (`2b4s-skfm`); the other three ICAEN datasets still
answer 200, and the catalogue has no replacement. The platform handled it as designed: the 403 is
a client error, so it is **not retried**; only that step fails, the run ends `partial` and the
other datasets are stored; nothing already stored is deleted.

The gap was a fresh install, which would have had no self-consumption data at all. Now, when the
step fails on a database without that data, the ETL loads `ingestion/etl/data/self_consumption_snapshot.json`
(the aggregates of the last good download, 15 Dec 2026: 438 rows, 3,073 MW) and records it in the
step (`fallback`). The step still counts as failed, so the run stays `partial` and the error stays
visible in `/etl/icaen/results` and `/health`. Tests: `test_self_consumption_403_*` in `tests/test_etl.py`.

If `docker compose stop` answers `permission denied` (snap Docker with AppArmor), see the
note: this is the snap Docker AppArmor, not the project; `sudo aa-remove-unknown` or restarting Docker may fix it (not tested here). Meanwhile a new `COMPOSE_PROJECT_NAME` and other ports avoid having to stop anything.
