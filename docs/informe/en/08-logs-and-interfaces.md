# 8 Logs and interfaces

## 8.1 Logging strategy

Both services write **one JSON line per event** to the standard output, and Docker collects it. Every line has the time, level, service and a **`request_id`**.

- **One request, one ID.** The API creates a `request_id` for every request (or uses the `X-Request-ID` header if the client sends one) and returns it in the answer. It also sends it to the ingestion service, so we can follow one request through both services.
- **No secrets in the logs.** A filter hides passwords and tokens, and a test checks it. We searched the logs of the demo for the admin password, the JWT secret and tokens and found **0 matches**.
- **Access log.** One line per request with method, route, status, duration and user.
- **Usage statistics.** The same data go to the `request_log` table in batches every 2 seconds, and rows older than 30 days are deleted.

**Code listing 3.** A manual load followed by its `request_id` through both services (real log, shortened).

```json
{"level": "INFO", "service": "ingestion", "request_id": "demo-0001", "message": "etl run queued", "source": "icaen"}
{"level": "INFO", "service": "api", "request_id": "demo-0001", "message": "request", "method": "POST", "path": "/etl/{source}/run", "status": 202, "duration_ms": 9.99}
{"level": "WARNING", "service": "ingestion", "request_id": "demo-0001", "message": "external call failed", "retryable": false, "error": "icaen answered HTTP 403"}
{"level": "INFO", "service": "ingestion", "request_id": "demo-0001", "message": "etl run finished", "status": "partial", "fetched": 1710, "stored": 1704, "errors": 1}
```

The sample shows the same request ID in the API and the ingestion service, and the 403 from section 6.4 logged as "not retryable".

## 8.2 User and admin interfaces

The web is in Catalan and works on mobile. After signing in, the user sees the **atlas** (Figure 4): a 3D map of Catalonia on the real relief. Each county has a column and a curtain that go up to its score, and the colour shows the same score. The user can choose the technology, click a county and open its **county page** (Figure 5) with the score of each technology, the climate, the installations and a button to follow it and set an alert. There are also a summary page, a ranking with charts, the projects in the pipeline, light and dark themes and a quick search (Ctrl+K). We made the charts ourselves in SVG.

**Figure 4.** The atlas: real relief, one column and one curtain per county, filters and ranking.

![Figure 4](../img/fig-09-atles.png)

**Figure 5.** County page (top part): scores, resource compared with Catalonia.

![Figure 5](../img/fig-12-top.png)

The **admin panel** (Figure 6) lets an administrator manage users, start loads and watch their live progress and history, see the raw data and see the usage statistics and the state of each source.

**Figure 6.** Admin panel: loads and state of the sources.

![Figure 6](../img/fig-14-admin-carregues.png)
