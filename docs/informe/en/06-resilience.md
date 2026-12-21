# 6 Resilience and failure scenario

The platform depends on services we do not control, so it must keep working when they fail.

## 6.1 What we do

All calls to external sources go through one client.

**Table 6.** Resilience measures.

| Measure | How |
|---|---|
| Timeout | Every call has a timeout of 20 s |
| Retries | Temporary errors (timeout, 5xx, 429) are retried up to 4 times, waiting longer each time. Other 4xx errors are **not** retried, because asking again does not fix them |
| Circuit breaker | After 3 failures in a row, we stop calling that source for 5 minutes and use stored data (Nygard, 2018) |
| Steps | A load has steps (one per dataset). If one fails, the others continue and the load is `partial` |
| Degraded mode | The API only reads the database and every answer says how old the data is |
| `/health` | State of the database, ingestion and each source: last success, last error, circuit state |

## 6.2 Scenario A: we stop the ingestion service

We ran `docker compose stop ingestion` on 20/12/2026 with real data.

- `/health` says `degraded` and ingestion `unavailable`.
- The web shows a yellow "degraded mode" banner.
- The analysis endpoints still answer **200** in 24 ms, with the age of the data.
- `GET /etl/icaen/results` answers 200 from the database; `POST /etl/icaen/run` answers **503**.
- After `docker compose start ingestion`, `/health` is `ok` again in 0.6 s.

**Figure 2.** Loads panel with the ingestion service stopped (interface in Catalan).

![Figure 2](../img/fig-06a-fallada-ingestio.png)

## 6.3 Scenario B: the external sources do not answer

We started ingestion with a proxy that does not exist. The ICAEN load ended `failed` in 15.7 s: 4 attempts per dataset with growing waits, and the circuit opened after the third dataset so the fourth failed at once. `/health` showed ICAEN as `failing` with the circuit `open`, and the analysis endpoints still answered 200 with stored data.

## 6.4 A real failure we did not plan

On 16/12/2026 the Generalitat closed the self-consumption dataset. Since then it answers **403**. The platform did what we designed: a 403 is not retried, only that step failed, the load was `partial` and nothing stored was deleted. But a fresh installation would have no self-consumption data, so now, if that step fails and the database is empty, we load a saved copy of the last good download. The error still shows in `/health`. This taught us that resilience also means deciding what to do when a source disappears.
