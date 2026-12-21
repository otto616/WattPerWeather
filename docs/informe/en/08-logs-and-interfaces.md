# 8 Logs and interfaces

## 8.1 Logging strategy

Both services write **one JSON object per line** to the standard output, which Docker collects (`docker compose logs`). Every line carries the timestamp, the level, the service, the module and a **`request_id`**.

- **One request, one identifier.** A middleware of the API gives a `request_id` to every request, or uses the one in the `X-Request-ID` header if the client sends it, and returns it in the response. All the log lines of that request carry it. Besides, the API sends it to the ingestion service as gRPC metadata, so that **the same request can be followed through both services**. Scheduled loads get one of their own (`etl-…`).
- **No secrets in the logs.** A filter masks passwords, tokens and authorization headers before writing (a test checks it), and the access log does not keep request bodies. We searched the demo logs for the admin password, the JWT secret, the internal secret and any token: **0 matches** in all the lines.
- **Access log.** One line per request with method, route (the template, `/etl/{source}/run`, not the URL with data), status, duration and user.
- **Usage statistics.** The same data are stored in the `request_log` table for the usage panel. They are written **in batches every 2 seconds** from a background thread, so that no request has to wait for an extra write. Rows older than 30 days are deleted automatically.

**Code listing 3.** A manual load followed by its `request_id` in the API and in the ingestion service (real log of 20/12/2026, fields trimmed).

```json
{"ts": "19:21:06.501", "level": "INFO", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "etl run queued", "run_id": "8a6a7763…", "source": "icaen"}
{"ts": "19:21:06.502", "level": "INFO", "service": "api", "request_id": "demo-informe-20dec-0001", "message": "request", "method": "POST", "path": "/etl/{source}/run", "status": 202, "duration_ms": 9.99, "user_id": 1}
{"ts": "19:21:06.503", "level": "INFO", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "etl run started", "run_id": "8a6a7763…", "source": "icaen"}
{"ts": "19:21:06.779", "level": "INFO", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "external call ok", "status": 200, "attempt": 1, "url": "…/resource/dh5g-4nit.json"}
{"ts": "19:21:07.608", "level": "WARNING", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "external call failed", "attempt": 1, "retryable": false, "url": "…/resource/2b4s-skfm.json", "error": "icaen answered HTTP 403 …"}
{"ts": "19:21:07.613", "level": "ERROR", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "etl step failed", "step": "self_consumption"}
{"ts": "19:21:09.440", "level": "INFO", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "etl run finished", "status": "partial", "fetched": 1710, "stored": 1704, "errors": 1}
```

The sample shows both things of this section: the request goes from the API to the ingestion service with the same identifier, and the 403 of self-consumption (section 6.4) is logged as not retryable (`retryable: false`). The rest of the load continues.

## 8.2 Interfaces

The web has two parts: the **user** part and the **administration panel**. It is in Catalan and adapts to mobile devices.

**User web.** After signing in or registering (Figure 8), the user arrives at the **atlas** (Figure 9). It is a 3D map of Catalonia on the **real relief** (an open elevation model) that can be moved, zoomed and rotated. Every county has a **column and a curtain that rise to the chosen score** (opportunity, resource or already built) and is painted with the same colour; everything that is not Catalonia is shown in grey so that the 43 counties stand out. The technology can be chosen (Figure 10, wind view, with turbines), a county can be clicked to see its card with the score of each technology (Figure 11), and the **county page** can be opened (Figure 12) with the climate, the installations and the button to follow it. There is also a **summary** of Catalonia, the **ranking** (Figure 16) with a chart that puts resource and saturation in the same place and a table that can be sorted and searched, the **projects in the pipeline** and the **followed counties** with alerts. Navigation is a side bar (on mobile, a bottom bar), with light and dark themes and a quick search with **Ctrl+K**. The charts are our own (SVG, no libraries).

Why a map like this: we wanted the question to be answerable at a glance. Since height is the score, the map is also the chart. The brand uses the **senyera** (the Catalan flag) and one colour per technology (amber for sun, green for wind and blue for water).

**Administration panel.** The administrator manages **users** (create, edit, change the role, deactivate, delete; Figure 13), starts **loads** and sees their live progress and history (Figure 14), looks at the **raw data** and sees the **usage statistics** and the state of each external source (Figure 15).

The figures are screenshots of the real system (its interface is in Catalan).

@@FIGS@@
