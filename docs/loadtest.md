# Load test (N2) and cost of the gRPC hop (E3)

Run on 15 Dec 2026 on a MacBook (Apple Silicon, Docker Desktop), whole platform
in Docker Compose, 2 Uvicorn workers, real data (2 years × 43 counties of weather
and river data, all ICAEN data). Raw Locust CSVs are in `loadtest/results/`.

## Method

* Tool: Locust 2.32 in a container on the same Docker network, against our own API
  only (never against the public APIs).
* Virtual users share one account (set-up calls are kept out of the statistics) and
  wait 0.1–0.5 s between requests (`WAIT_MIN`, `WAIT_MAX`).
* Endpoints: `GET /analytics/opportunity-ranking?technology=all` and
  `GET /analytics/potential-vs-installed?technology=solar` (analytical, both
  sources) and `GET /counties` (simple read), mixed 3 : 2 : 2.
* Two load levels, 10 and 50 concurrent users, 60 s each.
* The per-user rate limit was raised for the test (`USER_RATE_LIMIT_PER_MINUTE=1000000`),
  otherwise it would answer 429 and measure the limiter instead of the platform.

Commands: see the README ("Load test").

## Results

| Run | Endpoint | Requests | RPS | Median ms | p95 ms | Error rate |
|---|---|---:|---:|---:|---:|---:|
| baseline, 10 users | analytics/opportunity-ranking | 795 | 13.4 | 18 | 35 | 0.00 % |
| baseline, 10 users | analytics/potential-vs-installed | 531 | 9.0 | 17 | 32 | 0.00 % |
| baseline, 10 users | counties | 531 | 9.0 | 4 | 11 | 0.00 % |
| baseline, 10 users | **all** | 1857 | **31.4** | **16** | **31** | 0.00 % |
| baseline, 50 users | analytics/opportunity-ranking | 3654 | 61.7 | 19 | 170 | 0.00 % |
| baseline, 50 users | analytics/potential-vs-installed | 2524 | 42.6 | 18 | 180 | 0.00 % |
| baseline, 50 users | counties | 2406 | 40.6 | 4 | 75 | 0.00 % |
| baseline, 50 users | **all** | 8584 | **144.9** | **16** | **140** | 0.00 % |
| with cache, 10 users | analytics/opportunity-ranking | 801 | 13.5 | 8 | 17 | 0.00 % |
| with cache, 10 users | analytics/potential-vs-installed | 548 | 9.3 | 8 | 16 | 0.00 % |
| with cache, 10 users | counties | 548 | 9.3 | 8 | 16 | 0.00 % |
| with cache, 10 users | **all** | 1897 | **32.1** | **8** | **16** | 0.00 % |
| with cache, 50 users | analytics/opportunity-ranking | 4127 | 69.8 | 4 | 9 | 0.00 % |
| with cache, 50 users | analytics/potential-vs-installed | 2714 | 45.9 | 3 | 8 | 0.00 % |
| with cache, 50 users | counties | 2758 | 46.7 | 3 | 8 | 0.00 % |
| with cache, 50 users | **all** | 9599 | **162.4** | **3** | **8** | 0.00 % |

## Bottleneck and improvement

**Bottleneck.** Without cache every analytical request recomputes the whole
county table: four aggregate queries over ~31,000 weather rows and ~31,000 river
rows, plus the installed-capacity and data-quality queries, then the scores in
Python. At 10 users this costs ~17 ms; at 50 users the requests queue for the two
workers' threads and the database, and the p95 of the analytical endpoints jumps
to 170–180 ms (5× the median), dragging even the trivial `/counties` read to a
75 ms p95. Throughput is bounded by the users' think time (a closed workload), so
latency, not RPS, is the signal.

**Improvement: versioned in-memory cache** (`backend/wpw/api/services/cache.py`).
Analytical answers only change when an ETL run finishes, so results are cached
per parameter set, keyed by the time of the last finished run (a new run
invalidates everything), with a 5-minute TTL. Toggle: `ANALYTICS_CACHE_ENABLED`.

| 50 users | p50 before → after | p95 before → after | RPS before → after |
|---|---|---|---|
| opportunity-ranking | 19 → 4 ms | 170 → 9 ms | 61.7 → 69.8 |
| potential-vs-installed | 18 → 3 ms | 180 → 8 ms | 42.6 → 45.9 |
| all endpoints | 16 → 3 ms | 140 → 8 ms | 144.9 → 162.4 |

p95 is ~20× lower at 50 users and no request failed in any run. Trade-offs: each
worker has its own cache (a miss per worker after each ETL run), and data written
by a run still in progress is visible only when it finishes. A shared cache
(Redis) or materialised views would be the next steps with more workers or hosts.

## Cost of the internal gRPC hop (Module E, E3)

Same operation (result of the last run of a source) through the ingestion
service over gRPC (`?transport=grpc`) and reading the shared database directly
(`?transport=db`), same users, same run:

| Users | Path | Requests | RPS | Median ms | p95 ms | Errors |
|---|---|---:|---:|---:|---:|---:|
| 10 | direct database | 944 | 16.0 | 7 | 15 | 0 % |
| 10 | via gRPC | 968 | 16.4 | 9 | 17 | 0 % |
| 50 | direct database | 4828 | 81.7 | 3 | 7 | 0 % |
| 50 | via gRPC | 4827 | 81.7 | 4 | 8 | 0 % |

The hop adds about **1–2 ms** at the median and at the p95 (one more process,
serialisation, an HTTP/2 round trip on the internal network). That is small next to
an ETL run (seconds to minutes) and buys independent deployment and scaling of
the ingestion service, a typed versioned contract and the `WatchRun` progress
stream. The price that does matter is the extra failure mode: with the ingestion
service stopped the API keeps serving stored data and `/health` reports
`degraded`; after a restart the API drops its channel and reconnects within ~6 s.
