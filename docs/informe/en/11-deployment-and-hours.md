# 11 Deployment guide and hours

## 11.1 Deployment guide

**Requirements:** Docker with Compose v2. Nothing else is needed: Python, PostgreSQL and nginx are inside the images.

**Start with one command:**

```bash
git clone https://github.com/otto616/WattPerWeather.git && cd WattPerWeather
./start.sh
```

`start.sh` creates the `.env` file from `.env.example` with **random secrets** (database, JWT, the internal gRPC secret and the administrator password), shows the admin password and runs `docker compose up --build -d`. To do it by hand: `cp .env.example .env`, fill in the secrets and `docker compose up --build -d`.

On 20/12/2026 we tested it from a **clean clone** of GitHub in a new folder: the platform started in **24 seconds** and passed the smoke test (`scripts/smoke.sh`, 22 checks). Continuous integration does the same on every *push*: it builds the images, starts the stack and runs the smoke test.

**Where everything is:**

| What | Where |
|---|---|
| Web (user and admin) | http://localhost:8080 |
| API and Swagger | http://localhost:8000/docs (or `/api/docs` through the web) |
| Health | http://localhost:8000/health |
| Logs | `docker compose logs -f api ingestion` |

Ports can be changed with `WEB_PORT` and `API_PORT` in `.env`.

**The first load** starts by itself on startup. The ICAEN one takes a few seconds. The Open-Meteo one downloads two years of history and takes a few minutes; meanwhile, `/health` says `degraded` and the analysis pages indicate which data are missing. Later loads are incremental.

**Stop and delete:** `docker compose stop` stops the services and keeps the data. `docker compose down -v` deletes everything, including the database.

**Production.** All configuration comes from environment variables (template in `.env.example`) and the repository has no secrets. With `ENVIRONMENT=production` (the default value in Docker Compose), every service **refuses to start** if any of the secrets it uses still has the default value or the template one. CORS only admits the origins of the web.

**Tests and load test:**

```bash
# tests (77), first time: PYTHON=python sh scripts/gen_proto.sh
cd backend && pytest                                   # with in-memory SQLite
TEST_DATABASE_URL=postgresql+psycopg://… pytest        # the same suite against PostgreSQL

# smoke test against the running stack
scripts/smoke.sh http://localhost:8080

# load test (section 7)
ANALYTICS_CACHE_ENABLED=false USER_RATE_LIMIT_PER_MINUTE=1000000 docker compose up -d api
docker compose --profile loadtest run --rm -e LABEL=nocache locust
```

**Failure scenarios** (section 6): `docker compose stop ingestion` (A) and `docker compose -f docker-compose.yml -f docker-compose.fail.yml up -d ingestion` (B).

## 11.2 Hours per person and module

The statement asks for the time spent by each member on each module. Table 10 gives each member's estimate: 10 hours per person.

**Table 10.** Hours spent per person and module.

| Module | Otto (h) | Unai (h) |
|---|---|---|
| A · Data integration and ETL | 1 | 2 |
| B · REST API, auth and analytics | 1 | 2 |
| C · User and admin interface | 4 | 0.5 |
| D · Deployment | 0.5 | 0.5 |
| N1 · Resilience | 0.5 | 1 |
| N2 · Load test | 0.5 | 1 |
| N3 · Security, logs and tests | 0.5 | 1 |
| E · gRPC | 0.5 | 1.5 |
| Report and presentation | 1.5 | 0.5 |
| **Total** | **10** | **10** |
