# 6 Resilience and failure scenario

The platform depends on services we do not control. The goal is that it **keeps working when the sources do not** and that it says clearly what is happening.

## 6.1 Strategy

All calls to external sources go through a single client (`wpw/ingestion/http_client.py`). Table 6 summarises the measures.

**Table 6.** Resilience measures.

| Measure | How we do it |
|---|---|
| Maximum time | Every call has an explicit *timeout* of 20 s |
| Retries | Transient errors (timeout, connection error, 5xx and 429) are retried up to **4 attempts**, with **growing waits** (exponential with a random part). If the source sends `Retry-After`, we respect it. Other 4xx errors are **not retried**: repeating a wrong request does not fix it |
| Pace | Pauses between requests so as not to exceed the limit of each source (section 3) |
| *Circuit breaker* | After 3 consecutive failures of a source, we stop calling it for 5 minutes and answer with stored data. After that time, **one single test call** is made: if it goes well, the way is opened again |
| Step by step | Each load has steps (one per dataset). If one fails, the others continue and the load is left as `partial`; what was already stored is never deleted |
| Degradation | The API only reads the database; every response carries the age of the data (`data_quality`) |
| `/health` | State of the database, the ingestion service and each source: last success, last error, circuit state and age |
| Recovery | If the ingestion service restarts, loads left halfway are closed as failed; the API rebuilds the gRPC connection by itself |

A *circuit breaker* (Nygard, 2018) works like the circuit breaker at home: if a source fails again and again, it is better to "cut the current" for a while than to keep waiting for it on every request.

## 6.2 Scenario A: the ingestion service is stopped

We rehearsed it on 20/12/2026 with the final version and real data (`docker compose stop ingestion`). The result is in Table 6a and Figure 5.

**Table 6a.** Scenario A.

| Check | Result |
|---|---|
| `GET /health` | `degraded`; ingestion `unavailable`; database `up` |
| Web | Yellow banner: "Degraded mode: the load service does not respond. Stored data are shown, with their age." |
| `GET /analytics/opportunity-ranking` | **200** in 24 ms, with the age of each source |
| `GET /etl/icaen/results` | **200**, `served_from: "database"` (the gRPC call fails and the API reads the database) |
| `POST /etl/icaen/run` | **503** with the common error format and the `request_id` |
| Recovery | `docker compose start ingestion`: in **0.6 s** `/health` is `ok` again |

**Figure 5.** Loads panel with the ingestion service stopped: degraded-mode banner and service "unavailable" (interface in Catalan).

![Figure 5](../img/fig-06a-fallada-ingestio.png)

There was an effect we had not foreseen and that can be explained in the demo. When we stopped the container, a scheduled Open-Meteo load was running. When it started again, the service closed it as failed ("interrupted by a service restart") instead of leaving it "running" forever.

## 6.3 Scenario B: the external sources do not answer

Here the ingestion service works, but every call to the internet fails. To test it, we start it again with a proxy that does not exist (`docker-compose.fail.yml`). Table 6b and Figure 6 show the result.

**Table 6b.** Scenario B.

| Check | Result |
|---|---|
| ICAEN load | Ends **`failed` in 15.7 s** |
| Retries (log) | 4 attempts per dataset, with waits of about 0.85 s, 1.1 s and 3.7 s |
| *Circuit breaker* | It opens after the third dataset; the fourth fails instantly ("circuit open") without waiting |
| `GET /health` | `degraded`; ICAEN `failing`, circuit `open` and the last error |
| Web | Banner "Degraded mode: ICAEN is failing (circuit open)"; the history keeps the failed load (4 errors) |
| `GET /analytics/summary` | **200** with the stored data |

**Figure 6.** Loads panel with the ICAEN source down: open circuit and failed load in the history (interface in Catalan).

![Figure 6](../img/fig-06b-fallada-font.png)

## 6.4 A real failure we had not prepared

On 16/12/2026 the Generalitat closed the **self-consumption** dataset (`2b4s-skfm`). Since then it answers **403 "You must be logged in"** and the catalogue has no dataset that replaces it. The other three ICAEN datasets are still open.

The platform reacted as designed. A 403 is a client error and **is not retried**. Only that step fails, the load is left as `partial` and the data of wind farms, plants and the register are stored. Nothing already stored is deleted. We saw it in the history (the first partial load is from 16/12) and when testing a clean clone of the repository.

The problem was a **fresh installation**: it would have no self-consumption data and the solar saturation would come out lower. So, if this step fails and the database has none, an **aggregated copy of the last good download** (15/12/2026: 438 rows, 3,073 MW), which we keep in the repository, is now loaded, and the load says so. The step still counts as failed, because the error must remain visible in `/health`. Two tests cover it.

This case taught us that resilience is not only about surviving an outage of a few minutes. We also have to decide what to do when a source stops existing.
