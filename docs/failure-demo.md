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

Rehearsed on 15 Dec 2026 against the real stack (PostgreSQL, final image): the ICAEN run
ends `failed` in about 17 s (4 attempts per dataset with backoff), the circuit opens, the
history keeps the failed run and `/analytics/*` keeps answering 200.

If `docker compose stop` answers `permission denied` (snap Docker with AppArmor), see the
note in [ESTAT.md](ESTAT.md).
