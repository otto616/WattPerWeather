# 7 Load test

## 7.1 Method

We used Locust (Locust, n.d.) in a container on the same Docker network, only against our own platform. It called two analysis endpoints and one simple endpoint (`/counties`), with **10 and 50 users**, **60 seconds** each. We measured requests per second, the median, the 95th percentile (p95) and the errors. Everything ran on one laptop with real data (about 31,000 weather rows). The final numbers are from 20/12/2026 and the CSV files are in `loadtest/results/`.

## 7.2 Results

**Table 7.** Results without and with cache.

| Users | Version | Requests/s | Median | p95 | Errors |
|---:|---|---:|---:|---:|---:|
| 10 | no cache | 31.8 | 15 ms | 26 ms | 0 % |
| 10 | cache | 32.5 | 8 ms | 15 ms | 0 % |
| 50 | no cache | 158.5 | 14 ms | 31 ms | 0 % |
| 50 | cache | 165.3 | 3 ms | 8 ms | 0 % |

**Figure 3.** p95 latency with 10 and 50 users, without and with cache.

![Figure 3](../img/fig-07-p95.png)

## 7.3 Bottleneck and improvement

Without a cache, every request recalculates everything: four aggregation queries on about 31,000 rows and then the scores in Python. We checked with `EXPLAIN ANALYZE` and the database was not the problem (the slowest query takes 4.4 ms). The cost was repeating the same work for every request.

**Improvement:** a cache in memory. The analysis only changes when a load finishes, so the cache key includes the time of the last load, and old entries are never used. With 50 users the p95 went from 31 ms to 8 ms, about four times faster, with no errors.

## 7.4 Limits of this test

An earlier test (15/12) gave a p95 of 140 ms without cache, and we could not find a single reason for the difference (the laptop was busier and the saturation formula changed). We report the final numbers and keep the old ones in `docs/loadtest.md`. Everything was measured on one computer, so the test tool and the platform compete for the same CPU. The cache is per process, so with several machines a shared cache (Redis) would be needed.
