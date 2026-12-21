# 2 Architecture and design decisions

## 2.1 Overview

The platform is made of **four services** that start together with Docker Compose and a single command (`./start.sh`). Figure 1 shows how they are connected.

**Figure 1.** Architecture of WattPerWeather: browser, web (nginx), API (FastAPI), ingestion service (gRPC) and database (PostgreSQL), with the three Docker networks.

![Figure 1](../img/fig-01-arquitectura.png)

What each part does:

- **Web (nginx).** It serves the page (HTML, CSS and JavaScript without a framework) and acts as the front door: everything starting with `/api` is passed to the API. Since the browser talks to a single origin, CORS does not need to be opened in production.
- **API (FastAPI)** (FastAPI, n.d.). It is the only public part with data. It checks who the user is (JWT), which role they have, validates every parameter, computes the analysis and answers in JSON. It also offers `/health` and the documentation (`/docs`).
- **Ingestion service.** It runs the loads (ETL) of both sources in the background with a scheduler (Open-Meteo every 6 h and ICAEN every 24 h). The API talks to it over **gRPC** (module E, section 10).
- **Database (PostgreSQL 16)** (PostgreSQL Global Development Group, n.d.). It is shared by the API and the ingestion service.

**What is public and what is not.** Docker has three networks. The `backend` network is **internal** (no access to the internet) and hosts the database, the API and the ingestion service. The `egress` network is the only one with internet access, and only the ingestion service is on it. The `frontend` network joins the web and the API. Neither the database nor the ingestion service publishes any port: from outside only the web (8080) and the API (8000) can be reached.

## 2.2 Two paths that never touch

There are two independent data flows:

1. **The load (in the background).** The scheduler or an administrator requests a load → the ingestion service downloads the data, cleans it and stores it in the database → the load is recorded in `etl_runs`.
2. **The query (from the user).** The browser asks for an analysis → the API computes it **only from the database** → it answers.

The important detail is that **when someone queries, the API never calls the external sources**. So, if Open-Meteo or the Generalitat's portal go down, or if the whole ingestion service goes down, the web keeps working with the stored data and tells how old it is (section 6).

A single Python package (`wpw`) holds the code of the API and of the ingestion service. They share the data model (`wpw/core`) and are built into **a single Docker image**; only the start command changes.

## 2.3 Decisions and discarded alternatives

Table 1 collects the main decisions: what we chose, why, and what we discarded.

**Table 1.** Design decisions and discarded alternatives.

| Decision | Why | Discarded (and why) |
|---|---|---|
| FastAPI + PostgreSQL | Typed validation and OpenAPI generated automatically; the data are tables by county and date; `INSERT … ON CONFLICT` makes loads idempotent | MongoDB (the analysis crosses sources and needs *joins*); Django (heavier for an API) |
| One Python package, two processes | The API and the ingestion service share the data model; a single image | Two repositories (duplicated models that end up out of sync) |
| Ingestion as a separate service over gRPC | It is deployed and scaled on its own; typed contract; progress *streaming* | Background tasks inside the API (a heavy or failing load would share a process with the queries) |
| Shared database | If the ingestion service goes down, the API keeps reading results and history | Having the API read everything over gRPC (one more failure mode for simple reads) |
| ICAEN instead of REData | ICAEN has every project with its municipality | REData: we tried it and it only gives Catalonia or Spain, never a county |
| Aggregate on the server with SoQL | The 143,000 and 250,000-row registers become about 2,000 rows | Downloading all rows (more traffic and closer to the limits) |
| Analysis computed on every query + cache | Data only change when a load finishes; the cache key includes the last load | Materialised views (more moving parts for only 43 counties) |
| Usage statistics written in batches | No extra database write per request | One `INSERT` per request (risk of a bottleneck under load) |
| Plain JavaScript + nginx | No build tool; same origin for `/api` | React (build tooling that this size does not need) |
| Access JWT (15 min) + refresh (7 days) with rotation (Jones et al., 2015) | Short, revocable sessions, without state on the server | Sessions stored on the server |

Two decisions were confirmed by tests. The **shared database**: with the ingestion service stopped, history and results are still served (section 6). The **aggregation on the server**: with 50 users, no analysis query takes more than 5 ms in PostgreSQL (section 7).
