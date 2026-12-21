# 7 Load test

## 7.1 Method

- **Tool**: Locust 2.32 (Locust, n.d.), in a container on the same Docker network. Only against our platform, **never against the public APIs** (no data load runs during the test).
- **Endpoints**: two analytical ones that cross both sources (`/analytics/opportunity-ranking` and `/analytics/potential-vs-installed`) and a simple read (`/counties`), in a 3 : 2 : 2 proportion.
- **Levels**: **10 and 50** simultaneous users, **60 s** each level. Every user waits between 0.1 and 0.5 s between requests.
- **Measures**: requests per second, median, **95th percentile** (the time that 95 % of the requests do not exceed) and error rate.
- **Environment**: a laptop (Apple Silicon, Docker Desktop), the whole platform in Docker Compose, 2 API processes and real data (31,734 days of weather and 31,777 of river flow for 43 counties). The per-user request limit was raised during the test; otherwise we would have measured the limiter and not the platform.

The final figures are from 20/12/2026, with the code that is delivered. Locust's CSV files are in `loadtest/results/`.

## 7.2 Results

**Table 7.** Results without and with cache (all requests together; the detail per endpoint is in `docs/loadtest.md`).

| Users | Version | Requests | Requests/s | Median | p95 | Errors |
|---:|---|---:|---:|---:|---:|---:|
| 10 | no cache | 1,882 | 31.8 | 15 ms | 26 ms | 0 % |
| 10 | with cache | 1,924 | 32.5 | 8 ms | 15 ms | 0 % |
| 50 | no cache | 9,365 | 158.5 | 14 ms | 31 ms | 0 % |
| 50 | with cache | 9,767 | 165.3 | **3 ms** | **8 ms** | 0 % |

With 50 users, the two analytical endpoints go from a p95 of 34–35 ms to 7–8 ms. **No request failed in any test.** Requests per second hardly change because every user waits between requests, so what matters is latency.

**Figure 7.** p95 latency with 10 and 50 users, without and with cache.

![Figure 7](../img/fig-07-p95.png)

## 7.3 Bottleneck and improvement

**Bottleneck.** Without a cache, every analysis request recomputes everything: four aggregation queries over about 31,000 weather rows and 31,000 river rows, plus installed power and data quality, and then the scores in Python. We checked with `EXPLAIN ANALYZE` whether the database was the problem, and it was not: the slowest query takes 4.4 ms. An index would not help either, because the query reads half of the table. The cost is repeating all this work on every request.

**Improvement: versioned cache** (`wpw/api/services/cache.py`). Analysis responses only change when a load finishes. So we keep them in memory by parameters, with a key that includes the time of the last finished load: when a new one finishes, all entries become old by themselves. They also expire after 5 minutes.

**Result (50 users):** median from 14 to 3 ms and p95 from 31 to 8 ms (about 4 times less).

## 7.4 Honesty about the figures

- On 15/12 we made a first test with the same method. The version with cache gave the same (p95 of 8 ms), but the version **without** cache gave a p95 of **140 ms** with 50 users, and now it gives 31–35 (two tests). We could not isolate a single cause. Between the two dates the laptop was less loaded and the saturation computation changed (90th percentile instead of the maximum, 16/12). We present the final figures and leave those of 15/12 in `docs/loadtest.md`. The conclusion is the same: the bottleneck is recomputing, and with the cache the p95 no longer grows with the number of users.
- Everything was measured **locally and on a single computer**: the test tool and the platform compete for the same processor.
- The cache is **in memory and per process**: every API process has its own, and after each load each one has to compute once again. With more machines, the next step would be a shared cache (Redis) or materialised views.

The cost of the gRPC hop, which we also measured with Locust, is in section 10.
