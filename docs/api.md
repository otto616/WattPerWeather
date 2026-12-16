# API guide

The complete, always up-to-date reference is the OpenAPI document served by the
API: **http://localhost:8000/docs** (Swagger UI, served by the API itself so it works offline) and `/openapi.json`.
Each analytical endpoint there explains how to interpret its metrics; formulas are
in [analytics.md](analytics.md).

## Authentication flow

```
client                                   API
  │ POST /auth/register {email,password}  │  201 user (role "user"; only an admin may create an admin)
  │ POST /auth/login    {email,password}  │  200 {access_token (15 min), refresh_token (7 days), expires_in, role, user_id}
  │ GET /analytics/...  Authorization: Bearer <access>
  │ …access expires → 401
  │ POST /auth/refresh  {refresh_token}   │  200 new access + NEW refresh (the old one is revoked: rotation)
  │ POST /auth/logout   {refresh_token}   │  204 (refresh token revoked)
```

* Passwords are stored as bcrypt salted hashes (cost 12).
* A wrong e-mail and a wrong password give the **same** 401 body and take the same
  time (bcrypt runs against a dummy hash), so the login cannot reveal accounts.
* Reusing a rotated refresh token revokes the whole token family (theft detection).
* Deleting (soft) or disabling an account revokes its refresh tokens; its access
  tokens stop working at the next request.
* Rate limits: login/register 10 per minute per IP; 300 requests per minute per user.

## Conventions

* JSON everywhere; dates `YYYY-MM-DD`; timestamps ISO-8601 UTC.
* Pagination: `?page=1&limit=20` → `{"items": [...], "pagination": {"page","limit","total","pages"}}`
  (`/users` returns `page`, `limit`, `total`, `pages` at the top level, as in the statement).
* Errors: `{"error": {"code", "message", "details", "request_id"}}` with codes
  `bad_request`, `validation_error` (400), `unauthorized` (401), `forbidden` (403),
  `not_found` (404), `conflict` (409), `rate_limited` (429), `internal_error` (500),
  `bad_gateway` (502), `service_unavailable` (503), `gateway_timeout` (504).
* `X-Request-ID`: sent back on every response; send your own to correlate logs.
* `Idempotency-Key` on `POST /etl/{source}/run`: repeating it returns the same run.

## Sample: opportunity ranking

`GET /analytics/opportunity-ranking?technology=solar&limit=2`

```json
{
  "items": [
    {"rank": 1, "code": "18", "name": "Garrigues", "score": 0.83,
     "opportunity": {"solar": 0.83, "wind": 0.21, "hydro": 0.05, "all": 0.36},
     "potential": {"solar": 0.92, "wind": 0.35, "hydro": 0.07},
     "saturation": {"solar": 0.10, "wind": 0.4, "hydro": 0.3},
     "installed_mw": {"solar": 45.2, "wind": 98.0, "hydro": 12.1}}
  ],
  "pagination": {"page": 1, "limit": 2, "total": 43, "pages": 22},
  "meta": {"technology": "solar", "min_score": 0, "period": {"date_from": "2025-12-15", "date_to": "2026-12-14", "days": 365},
           "metrics": {"opportunity": "0-1. potential × (1 − saturation). High = good resource and little built yet."}},
  "data_quality": {"complete": true, "warnings": [], "sources": {"openmeteo": {"age_hours": 1.2, "stale": false}}}
}
```

(Values illustrative; run the request for current figures.)

## Sample: start an ETL run

```http
POST /etl/openmeteo/run
Authorization: Bearer <admin access token>
Idempotency-Key: 6c1e1c8e-0e49-4f7a-9a4e-4c8b1f2e0d11
```

```http
HTTP/1.1 202 Accepted
Location: /etl/runs/2f6a…
{"run_id": "2f6a…", "source": "openmeteo", "status": "queued", "fetched": 0, "stored": 0,
 "error": null, "started_at": null, "finished_at": null, "trigger": "manual", "reused": false}
```

`GET /etl/runs/2f6a…/events` then streams `text/event-stream` lines such as
`data: {"run_id": "2f6a…", "fetched": 1032, "stored": 1032, "errors": 0, "message": "weather_archive: 8 counties", "status": "running", "finished": false}`.

## Sample: health while the ingestion service is stopped

```json
{"status": "degraded",
 "database": {"status": "up", "latency_ms": 0.9},
 "ingestion_service": {"status": "unavailable", "error": "Ingestion service unavailable; stored data is still served"},
 "sources": {"openmeteo": {"status": "ok", "last_successful_run": "2026-12-15T18:40:02+00:00", "age_hours": 0.4,
                           "stale": false, "last_error": null, "circuit_state": "unknown"},
             "icaen": {"status": "ok", "…": "…"}}}
```
