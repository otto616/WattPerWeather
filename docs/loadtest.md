# Load test (N2) and cost of the gRPC hop (E3)

**Final run: 20 Dec 2026**, with the code that is delivered, on a MacBook (Apple Silicon,
Docker Desktop): whole platform in Docker Compose, 2 Uvicorn workers, real data
(31,734 weather rows and 31,777 river rows for 43 counties, all ICAEN data). A first run on
15 Dec 2026 is kept at the end for comparison. Raw Locust CSVs are in `loadtest/results/`
(`final-*` for the final run).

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

## Final results (20 Dec 2026)

| Run | Endpoint | Requests | RPS | Median ms | p95 ms | Error rate |
|---|---|---:|---:|---:|---:|---:|
| no cache, 10 users | analytics/opportunity-ranking | 816 | 13.8 | 17 | 28 | 0.00 % |
| no cache, 10 users | analytics/potential-vs-installed | 548 | 9.3 | 16 | 27 | 0.00 % |
| no cache, 10 users | counties | 518 | 8.8 | 3 | 8 | 0.00 % |
| no cache, 10 users | **all** | 1882 | **31.8** | **15** | **26** | 0.00 % |
| no cache, 50 users | analytics/opportunity-ranking | 3953 | 66.9 | 16 | 35 | 0.00 % |
| no cache, 50 users | analytics/potential-vs-installed | 2741 | 46.4 | 15 | 34 | 0.00 % |
| no cache, 50 users | counties | 2671 | 45.2 | 3 | 11 | 0.00 % |
| no cache, 50 users | **all** | 9365 | **158.5** | **14** | **31** | 0.00 % |
| no cache, 50 users (repeat) | **all** | 9300 | 157.4 | 14 | 35 | 0.00 % |
| with cache, 10 users | analytics/opportunity-ranking | 781 | 13.2 | 9 | 16 | 0.00 % |
| with cache, 10 users | analytics/potential-vs-installed | 572 | 9.7 | 7 | 13 | 0.00 % |
| with cache, 10 users | counties | 571 | 9.6 | 7 | 14 | 0.00 % |
| with cache, 10 users | **all** | 1924 | **32.5** | **8** | **15** | 0.00 % |
| with cache, 50 users | analytics/opportunity-ranking | 4142 | 70.1 | 4 | 8 | 0.00 % |
| with cache, 50 users | analytics/potential-vs-installed | 2831 | 47.9 | 3 | 7 | 0.00 % |
| with cache, 50 users | counties | 2794 | 47.3 | 3 | 8 | 0.00 % |
| with cache, 50 users | **all** | 9767 | **165.3** | **3** | **8** | 0.00 % |

**Before and after the cache, 50 users:**

| 50 users | p50 before → after | p95 before → after | RPS before → after |
|---|---|---|---|
| opportunity-ranking | 16 → 4 ms | 35 → 8 ms | 66.9 → 70.1 |
| potential-vs-installed | 15 → 3 ms | 34 → 7 ms | 46.4 → 47.9 |
| all endpoints | 14 → 3 ms | 31 → 8 ms | 158.5 → 165.3 |

The cache divides the median and the p95 of the analytical endpoints by about 4 at 50 users.
No request failed in any run. RPS barely moves because the workload is closed (each user
waits 0.1–0.5 s between requests), so latency is the signal, not throughput.

**Why the gain is smaller than on 15 Dec (p95 140 → 8 ms then, 31 → 8 ms now).** The run
without cache is the one that changed: its p95 at 50 users dropped from 140 to 31–35 ms (two
runs). The cached runs are the same on both days. We did not isolate one cause. Two
differences: the laptop was less loaded this time, and the saturation code changed on
16 Dec (90th percentile instead of the maximum). We report the final figures and keep the
first run below; the conclusion does not change (the cache removes the recomputation,
and the p95 no longer grows with the load).

**The database is not the bottleneck.** `EXPLAIN ANALYZE` on PostgreSQL of the queries
behind the analytics, on the same data:

| Query | Plan | Time |
|---|---|---:|
| Weather averages per county, 1 year | Seq scan + hash aggregate (selects half of the table, so an index would not help) | 3.1 ms |
| River discharge per county, 1 year | Seq scan + hash aggregate | 4.4 ms |
| Weather history of one county | Bitmap index scan on the primary key (county, date) | 0.1 ms |
| Usage per endpoint, last 24 h (`/admin/usage`) | Index scan on `ix_request_log_ts` | < 0.1 ms |
| ETL history of one source | Seq scan of ~20 rows | < 0.1 ms |

So the time goes to doing all of that on every request and computing the scores in Python,
which is what the cache avoids.

## Cost of the internal gRPC hop (Module E, E3), final run

| Users | Path | Requests | RPS | Median ms | p95 ms | Errors |
|---|---|---:|---:|---:|---:|---:|
| 10 | direct database | 966 | 16.3 | 7 | 13 | 0 % |
| 10 | via gRPC | 942 | 15.9 | 8 | 16 | 0 % |
| 50 | direct database | 4787 | 81.0 | 3 | 6 | 0 % |
| 50 | via gRPC | 4879 | 82.6 | 4 | 7 | 0 % |

The hop costs **1 ms at the median and 1–3 ms at the p95**, the same as on 15 Dec.

## First run (15 Dec 2026)

### Results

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

### Bottleneck and improvement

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

### Cost of the internal gRPC hop (Module E, E3)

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
