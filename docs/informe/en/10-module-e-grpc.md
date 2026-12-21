# 10 Module E: internal gRPC service

We moved the ingestion into its own service. The REST API keeps the same endpoints, but now it talks to the ingestion service using **gRPC** (gRPC Authors, n.d.), like an internal phone line with a fixed, typed script.

## 10.1 Contract (E1)

The contract is a versioned file, `proto/wpw_proto/ingestion/v1/ingestion.proto`. The Python code is generated when the image is built, so nobody edits it by hand. It has five calls:

| Call | Type | What it does |
|---|---|---|
| `StartRun` | unary | Starts a load. It has a client key: repeating it returns the same load |
| `GetRun`, `GetLatestRun` | unary | State of one load / last load of a source |
| `WatchRun` | server streaming | Sends the progress while the load runs |
| `GetStatus` | unary | State of the service and of each source, used by `/health` |

The idempotency is guaranteed in the database, because the key is unique in `etl_runs`.

## 10.2 Behaviour (E2)

- The `/etl/...` endpoints stay the same. The API receives the `WatchRun` stream and sends it to the browser as Server-Sent Events, so the admin sees a live progress bar.
- Every call has a **deadline** (3 s by default).
- gRPC errors become HTTP codes in one place: for example `UNAVAILABLE` → 503, `DEADLINE_EXCEEDED` → 504, `INVALID_ARGUMENT` → 400, `NOT_FOUND` → 404.
- The ingestion service has no public port. The API uses a **shared secret** (`x-internal-token`) and also sends the `x-request-id`.
- If the ingestion service is down, the API keeps serving stored data and `/health` says it is unavailable (scenario A in section 6).

**Figure 7.** Sequence of a manual load.

![Figure 7](../img/fig-17-sequencia-grpc.png)

Integration tests start a real gRPC server and connect the real API to it, with no mocks. They check the repeatable load, the live progress, the wrong secret and the 503 when the server is stopped.

## 10.3 Gains and costs (E3)

**What we gain:** we can deploy and scale the ingestion alone; a typed contract that fails when building if one side changes; and progress streaming without polling.
**What it costs:** one more process to run and configure (with a shared secret), a network hop on every call, and a new failure mode.

We measured the hop with Locust, using the same operation through gRPC and straight from the database.

**Table 9.** Cost of the gRPC hop.

| Users | Path | Median | p95 | Errors |
|---:|---|---:|---:|---:|
| 50 | straight to the database | 3 ms | 6 ms | 0 % |
| 50 | through gRPC | 4 ms | 7 ms | 0 % |

The hop costs about 1 ms. Compared with a load, which takes seconds or minutes, this is very little. The cost that matters is the new failure mode, so we used it for scenario A.
