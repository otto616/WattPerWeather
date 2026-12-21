# 11 Deployment guide and hours

## 11.1 Deployment

You only need Docker with Compose v2. To start everything:

```bash
git clone https://github.com/otto616/WattPerWeather.git && cd WattPerWeather
./start.sh
```

`start.sh` creates the `.env` file with random secrets, shows the admin password and runs `docker compose up --build -d`. We tested it from a clean clone: it started in 24 seconds and passed the smoke test (`scripts/smoke.sh`). The web is at http://localhost:8080, the API and Swagger at http://localhost:8000/docs and the health check at `/health`. The first Open-Meteo load downloads two years of data and takes a few minutes; meanwhile `/health` says `degraded`. In production the services refuse to start if a secret still has the default value. The tests (77) run with `cd backend && pytest`. Failure scenarios: `docker compose stop ingestion` (A) and the `docker-compose.fail.yml` file (B).

## 11.2 Hours per member and module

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
