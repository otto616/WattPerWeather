# 11 Guia de desplegament i hores

## 11.1 Guia de desplegament

**Requisits:** Docker amb Compose v2. No cal res més: Python, PostgreSQL i nginx van dins les imatges.

**Arrencar amb una ordre:**

```bash
git clone https://github.com/otto616/WattPerWeather.git && cd WattPerWeather
./start.sh
```

`start.sh` crea el fitxer `.env` a partir de `.env.example` amb **secrets aleatoris** (base de dades, JWT, secret
intern de gRPC i contrasenya de l'administrador), n'ensenya la contrasenya de l'admin i executa
`docker compose up --build -d`. Si es prefereix fer-ho a mà: `cp .env.example .env`, omplir els secrets i
`docker compose up --build -d`.

El 20/12/2026 ho vam provar des d'un **clon net** de GitHub en una carpeta nova: la plataforma va arrencar en
**24 segons** i va passar la prova de fum (`scripts/smoke.sh`, 22 comprovacions). La integració contínua fa el mateix a
cada *push*: construeix les imatges, arrenca la pila i hi passa la prova de fum.

**On és cada cosa:**

| Què | On |
|---|---|
| Web (usuari i admin) | http://localhost:8080 |
| API i Swagger | http://localhost:8000/docs (o `/api/docs` a través de la web) |
| Salut | http://localhost:8000/health |
| Logs | `docker compose logs -f api ingestion` |

Els ports es poden canviar amb `WEB_PORT` i `API_PORT` al `.env`.

**La primera càrrega** comença sola en arrencar. La de l'ICAEN triga uns segons. La d'Open-Meteo baixa dos anys
d'historial i triga uns minuts; mentrestant, `/health` diu `degraded` i les pàgines d'anàlisi indiquen quines dades
falten. Les càrregues següents són incrementals.

**Aturar i esborrar:** `docker compose stop` atura els serveis i manté les dades. `docker compose down -v` ho
esborra tot, també la base de dades.

**Producció.** Tota la configuració ve de variables d'entorn (plantilla a `.env.example`) i al repositori no hi ha
cap secret. Amb `ENVIRONMENT=production` (el valor per defecte a Docker Compose), cada servei **es nega a arrencar**
si algun dels secrets que fa servir encara té el valor per defecte o el de la plantilla. CORS només admet els
orígens de la web.

**Tests i prova de càrrega:**

```bash
# tests (77), primer cop: PYTHON=python sh scripts/gen_proto.sh
cd backend && pytest                                   # amb SQLite en memòria
TEST_DATABASE_URL=postgresql+psycopg://… pytest        # la mateixa suite contra PostgreSQL

# prova de fum contra la pila en marxa
scripts/smoke.sh http://localhost:8080

# prova de càrrega (secció 7)
ANALYTICS_CACHE_ENABLED=false USER_RATE_LIMIT_PER_MINUTE=1000000 docker compose up -d api
docker compose --profile loadtest run --rm -e LABEL=nocache locust
```

**Escenaris de fallada** (secció 6): `docker compose stop ingestion` (A) i
`docker compose -f docker-compose.yml -f docker-compose.fail.yml up -d ingestion` (B).

## 11.2 Hores per persona i mòdul

L'enunciat demana el temps dedicat per cada membre a cada mòdul. La taula 10 recull l'estimació de cadascú: 10 hores per persona.

**Taula 10.** Hores dedicades per persona i mòdul.

| Mòdul | Otto (h) | Unai (h) |
|---|---|---|
| A · Integració de dades i ETL | 1 | 2 |
| B · API REST, auth i analítics | 1 | 2 |
| C · Interfície d'usuari i d'admin | 4 | 0,5 |
| D · Desplegament | 0,5 | 0,5 |
| N1 · Resiliència | 0,5 | 1 |
| N2 · Prova de càrrega | 0,5 | 1 |
| N3 · Seguretat, logs i tests | 0,5 | 1 |
| E · gRPC | 0,5 | 1,5 |
| Informe i presentació | 1,5 | 0,5 |
| **Total** | **10** | **10** |
