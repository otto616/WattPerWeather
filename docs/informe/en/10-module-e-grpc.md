# 10 Module E: internal gRPC service

We separated the ingestion layer into a service of its own. The REST API keeps its endpoints, but behind the scenes it talks to the ingestion service over **gRPC** (gRPC Authors, n.d.), which is like an internal telephone between two programs, with a fixed and typed script.

## 10.1 Contract (E1)

The contract is a **versioned** `.proto` file in the repository: `proto/wpw_proto/ingestion/v1/ingestion.proto` (package `wattperweather.ingestion.v1`). The Python code for both sides is **generated when the image is built** (`scripts/gen_proto.sh`) and is not in the repository, so nobody edits it by hand. It has five calls:

| Call | Type | What it does |
|---|---|---|
| `StartRun` | unary | Starts a load of a source. It carries a **client key** (`request_key`): repeating it returns the same load, without starting another |
| `GetRun` | unary | State of a load |
| `GetLatestRun` | unary | Last load of a source (for `/etl/{source}/results`) |
| `WatchRun` | ***server streaming*** | Sends the progress of a load as it happens: records read, stored, errors and whether it has finished |
| `GetStatus` | unary | State of the service and of each source (circuit, whether a load is running, next load), for `/health` |

Idempotency is guaranteed in the database: the key is unique in `etl_runs`. So, even if two identical requests arrive at the same time, only one is created.

## 10.2 Behaviour (E2)

- **The A3 endpoints stay the same** (`/etl/{source}/run`, `/results`, `/history`), now with the gRPC service behind them. The admin panel shows the progress of `WatchRun`: the API receives the gRPC *stream* and forwards it to the browser with **Server-Sent Events** (`/etl/runs/{id}/events`). This way the progress bar is seen live.
- **Every call has a *deadline***: 3 s by default, and the time of the whole load for `WatchRun`.
- **gRPC states are translated to HTTP in a single place** (`wpw/api/grpc_client.py`, Table 9).
- **The ingestion service is not reachable from outside.** It is on the internal Docker network and publishes no port. The API authenticates with a **shared secret** sent as metadata (`x-internal-token`) and read from an environment variable. The `x-request-id` is also sent, which makes it possible to follow a request through both services (section 8.1).
- **If the ingestion service goes down**, the API keeps serving the stored data and `/health` says the service is unavailable. We used it as failure scenario A (section 6.2).

**Table 9.** Translation of gRPC states to HTTP.

| gRPC state | HTTP | When it happens |
|---|---|---|
| `INVALID_ARGUMENT` | 400 | Invalid source or key |
| `NOT_FOUND` | 404 | The load or the source do not exist |
| `FAILED_PRECONDITION`, `ALREADY_EXISTS` | 409 | A load of that source is already running |
| `RESOURCE_EXHAUSTED` | 429 | The ingestion service is saturated |
| `UNAUTHENTICATED`, `PERMISSION_DENIED` | 502 | The secrets of the two services do not match (our configuration error, not the client's) |
| `UNAVAILABLE` | 503 | The ingestion service does not answer |
| `DEADLINE_EXCEEDED` | 504 | The ingestion service takes too long |
| Any other | 502 | Unexpected error of the ingestion service |

**Figure 17.** Sequence of a manual load: admin → API → gRPC → ingestion → database, and the progress coming back through `WatchRun` and SSE.

![Figure 17](../img/fig-17-sequencia-grpc.png)

There are **integration tests** that start a real gRPC server inside the test and connect the real API to it, without mocks. They check the idempotent load from end to end, that the SSE forwards `WatchRun`, that a wrong secret is rejected and that, with the server stopped, the request gives 503 and the database is read.

## 10.3 What we gain and what it costs (E3)

**We gain:**

- **Deploying and scaling separately.** A heavy load does not share a process with the users' queries, and the ingestion service can be restarted without touching the API.
- **A typed and versioned contract.** If one side changes a field, the generated code does not fit and we see it when building the image, not in production.
- **Streaming.** `WatchRun` sends the progress when it happens, without the API having to ask every second.

**It costs us:**

- **One more process** to start, watch and configure (the shared secret).
- **A network hop** on every call (measured below).
- **A new failure mode**: the ingestion service can go down by itself. That is why the API reads results and history from the database if gRPC does not answer, and after a restart it rebuilds the channel by itself.

## 10.4 Measuring the hop (E3)

We measured the same operation (the result of the last load of a source) by two paths: through the ingestion service over gRPC (`?transport=grpc`) and reading the database directly (`?transport=db`). We did it with the same users and in the same Locust test of 20/12/2026 (Table 9b).

**Table 9b.** Cost of the gRPC hop.

| Users | Path | Requests | Requests/s | Median | p95 | Errors |
|---:|---|---:|---:|---:|---:|---:|
| 10 | straight to the database | 966 | 16.3 | 7 ms | 13 ms | 0 % |
| 10 | over gRPC | 942 | 15.9 | 8 ms | 16 ms | 0 % |
| 50 | straight to the database | 4,787 | 81.0 | 3 ms | 6 ms | 0 % |
| 50 | over gRPC | 4,879 | 82.6 | 4 ms | 7 ms | 0 % |

The hop costs **1 ms of median and between 1 and 3 ms of p95**, the same as we measured on 15/12. Compared with a load (seconds to minutes), it is very little. The cost that really matters is the new failure mode, which is why we used it as the scenario of the demo.
