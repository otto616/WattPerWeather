# 2 Architecture and design decisions

## 2.1 The four services

Figure 1 shows the system. Everything starts with one command (`./start.sh`).

**Figure 1.** Architecture of WattPerWeather.

![Figure 1](../img/fig-01-arquitectura.png)

- **Web (nginx).** It serves the pages and sends everything that starts with `/api` to the API, so the browser only talks to one address.
- **API (FastAPI)** (FastAPI, n.d.). It checks the user (JWT), calculates the analysis and answers in JSON. It also has `/health` and the documentation at `/docs`.
- **Ingestion service.** It downloads the data from the two sources on a schedule (Open-Meteo every 6 hours, ICAEN every 24 hours). The API talks to it using gRPC (section 10).
- **Database (PostgreSQL 16)** (PostgreSQL Global Development Group, n.d.). Shared by the API and the ingestion service.

Docker has three networks. The internal one has no internet and holds the database, the API and the ingestion service. Only the ingestion service has internet access. From outside you can only reach the web and the API.

The most important idea is that **when a user asks for data, the API never calls the external sources**. It only reads the database. So if Open-Meteo or ICAEN are down, the web still works with the stored data and says how old it is.

## 2.2 Decisions and what we discarded

**Table 1.** Main decisions.

| We chose | Why | We discarded |
|---|---|---|
| FastAPI + PostgreSQL | Automatic validation and OpenAPI docs; the data are tables, and `INSERT … ON CONFLICT` makes loads safe to repeat | MongoDB (we need joins between the two sources) |
| Ingestion as a separate service (gRPC) | It can be restarted and scaled alone; a heavy load does not slow down the users | Background tasks inside the API |
| Shared database | If ingestion is down, the API can still read the history | The API reading everything through gRPC |
| ICAEN instead of REData | ICAEN has each project with its municipality | REData: it only gives all of Catalonia, never one county |
| Cache of the analysis | The data only changes when a load ends | Materialised views (too complex for 43 counties) |
| JWT access (15 min) + refresh (7 days) (Jones et al., 2015) | Short sessions that can be revoked | Sessions stored on the server |
| Plain JavaScript + nginx | No build tools needed | React |
