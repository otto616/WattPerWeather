# WattPerWeather: pla per a la revisió de dijous 17 de desembre

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Un sistema que arrenca amb `docker compose up` i demostra el mòdul obligatori (ETL de dues APIs, API REST amb JWT i rols, anàlisi creuada, web d'usuari i d'admin, resiliència bàsica) en la revisió del 17 de desembre.

**Architecture:** Servei `api` (FastAPI) + `db` (PostgreSQL) + `web` (nginx amb HTML/JS estàtic). Els ETL viuen dins del paquet `app.etl` de l'API i el planificador (APScheduler) arrenca amb l'API; el servei gRPC separat (mòdul E) no entra en aquesta fase. La lògica d'anàlisi és en funcions pures (`app.analytics.indices`) separades dels endpoints.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL 16 (SQLite en memòria als tests), httpx, APScheduler, pytest + respx, Leaflet + Chart.js.

**Spec:** `docs/` de l'equip (document de seguiment del 10/12/2026 i enunciat `Project2_Web_Services_2026-27.pdf`).

## Global Constraints

- Cada crida a una API externa té **timeout explícit**; els errors transitoris (timeout, 5xx, 429) es reintenten amb **backoff exponencial** amb un màxim d'intents; els 4xx **no** es reintenten.
- `POST /etl/{source}/run` respon **202** amb l'identificador de l'execució; `GET /etl/{source}/results` i `GET /etl/{source}/history` (paginat). Fonts: `openmeteo` i `generalitat`. Tots **només per a admin**.
- Els ETL són **idempotents** i registren inici, final, registres obtinguts i guardats, i errors.
- **Almenys 5 endpoints analítics, 3 o més creuen les dues fonts.** Cada resposta analítica porta un bloc `data_quality`. Un format d'error únic a tota l'API.
- Cap secret al repositori: configuració per variables d'entorn amb `.env.example`.
- Logs JSON amb identificador de petició a totes les línies; mai contrasenyes ni tokens.
- **Almenys 10 proves automàtiques** (autenticació, un ETL amb l'API externa simulada, dos endpoints analítics).
- Els tests no toquen mai les APIs públiques reals.
- Una sola comanda per arrencar: `docker compose up`.

## Review Focus

- **Nuls a la resposta d'Open-Meteo** (valors `null` en arrays horaris o diaris): els índexs els salten i `data_quality` marca el dia com incomplet; mai un 500.
- **Comarca sense punts de riu:** l'índex hidràulic és `null` amb el motiu, i el rànquing la deixa fora amb una nota; no peta.
- **Noms de comarca diferents entre conjunts** (accents, majúscules, "Vall d'Aran"/"Aran"): s'unifiquen amb una taula d'àlies; les files que no es poden assignar es compten als errors de l'execució, no es perden en silenci.
- **Dues execucions iguals** (mateixa `request_key`, o repetir el mateix ETL): una sola execució i cap duplicat a la base de dades.
- **Dates i paràmetres fora de rang** (data futura més enllà de la previsió, `from` > `to`, tecnologia desconeguda): 422 amb el format d'error únic, o resposta amb `data_quality.complete = false`; mai un 500.
- **Font externa caiguda durant un ETL:** l'execució queda `failed` amb el text de l'error i l'API continua servint dades guardades amb la seva antiguitat.

---

## Repartiment i calendari

| Qui | Què | Quan |
|---|---|---|
| **Otto** | Models de dades, taula de comarques, client HTTP, ETL Open-Meteo i Generalitat, executor, planificador, `/etl/*`, índexs i els 6 endpoints analítics | Dt 15 i dc 16 |
| **Unai** | `docker-compose.yml` definitiu, autenticació i usuaris (JWT, rols, hash), `/health`, logs JSON amb `request_id`, format d'error únic, web d'usuari i d'admin | Dt 15 i dc 16 |
| **Tots dos** | Unir-ho, `.env.example`, README amb l'ordre d'arrencada, assaig de la demo i de l'escenari de fallada | Dc 16 tarda |
| **Dijous** | Revisió en classe | Dj 17 |

Fora del codi, abans de dijous: afegir Unai com a col·laborador del repo, confirmar amb el professor el parell d'APIs (Open-Meteo + Generalitat) i decidir què són els "recordatoris" del document.

**Contracte entre les dues parts.** Otto exposa els routers `app/routers/etl.py` i `app/routers/analytics.py` i les taules de dades. Unai posa `app/deps.py::require_admin` i `require_user` (ara són stubs que deixen passar tot) i `app/routers/auth.py`, `users.py`, `health.py`. La web de l'Unai consumeix els endpoints analítics tal com surten a `/docs`.

---

## Part d'Otto

### Task 1: Esquelet base, models i taula de comarques

**Files:**
- Create: `docker-compose.yml`, `.env.example`, `.gitignore`, `api/Dockerfile`, `api/requirements.txt`, `api/app/main.py`, `api/app/core/config.py`, `api/app/db/session.py`, `api/app/db/models.py`, `api/app/data/zones.py`, `api/app/deps.py`
- Test: `api/tests/test_zones.py`

**Interfaces:**
- Produces: `Settings` (pydantic-settings) amb `database_url`, `scheduler_enabled`; `get_session() -> Iterator[Session]`; models `Zone`, `RiverPoint`, `WeatherDaily`, `RiverDischarge`, `InstalledCapacity`, `EtlRun`; `ZONES: list[ZoneSeed]` (43 comarques amb `code`, `name`, `lat`, `lon`, `area_km2`), `RIVER_POINTS: list[RiverSeed]`, `normalize_name(raw: str) -> str` i `zone_code_for(raw: str) -> str | None`; `require_admin()` stub a `deps.py`.

- [ ] **Step 1: Test** `test_zones.py`: `len(ZONES) == 43` (42 històriques + el Lluçanès, creat el 2023); `zone_code_for("Vall d'Aran")` i `zone_code_for("Aran")` tornen el mateix codi; `zone_code_for("  baix EBRE ")` troba el Baix Ebre; `zone_code_for("inventada") is None`; tots els `RIVER_POINTS` apunten a codis existents.
- [ ] **Step 2:** Executa `pytest api/tests/test_zones.py -v`. Esperat: falla (mòdul inexistent).
- [ ] **Step 3:** Implementa l'esquelet i `zones.py`. Taules: `weather_daily` (PK `zone_id, day, kind`), `river_discharge` (PK `point_id, day`), `installed_capacity` (únic `source, zone_id, tech, status, ref_year`), `etl_runs` (`request_key` únic i anul·lable). `normalize_name` treu accents, majúscules i espais.
- [ ] **Step 4:** Executa el test. Esperat: PASS.
- [ ] **Step 5:** Commit `add skeleton, models and county table`.

### Task 2: Client HTTP resilient

**Files:**
- Create: `api/app/clients/http.py`
- Test: `api/tests/test_http_client.py`

**Interfaces:**
- Produces: `class ExternalSourceError(Exception)`; `def get_json(client: httpx.Client, url: str, params: dict | None = None, *, timeout: float = 10.0, max_attempts: int = 3, base_delay: float = 0.5, sleep: Callable[[float], None] = time.sleep) -> Any`.

- [ ] **Step 1: Tests** (amb `respx`): `test_retries_on_503_then_succeeds` (503, 503, 200 → torna el JSON i `sleep` s'ha cridat amb 0.5 i 1.0), `test_gives_up_after_max_attempts` (llança `ExternalSourceError`), `test_does_not_retry_on_404` (una sola crida), `test_retries_on_429_and_timeout`, `test_passes_explicit_timeout`.
- [ ] **Step 2:** Executa. Esperat: falla.
- [ ] **Step 3:** Implementa. Espera `base_delay * 2**(intent-1)` més un jitter petit que no s'aplica quan es passa `sleep` simulat. Cap URL ni resposta es posa en els logs amb secrets.
- [ ] **Step 4:** Executa. Esperat: PASS.
- [ ] **Step 5:** Commit `add resilient http client`.

### Task 3: ETL d'Open-Meteo

**Files:**
- Create: `api/app/etl/openmeteo.py`, `api/app/etl/upsert.py`
- Test: `api/tests/test_etl_openmeteo.py`

**Interfaces:**
- Consumes: `get_json`, `ZONES`, `RIVER_POINTS`, models.
- Produces: `def upsert(session, model, rows: list[dict], key: list[str]) -> int` (dialecte-neutre: PostgreSQL i SQLite); `def wind_capacity_factor(v_ms: float | None) -> float | None` (0 sota 3 m/s, cub fins a 12, 1 fins a 25, 0 per sobre); `def run_openmeteo(session, client, *, today: date, sleep=...) -> EtlResult` amb `EtlResult(fetched: int, stored: int, errors: list[str])`.

- [ ] **Step 1: Tests** amb respostes simulades: `test_wind_capacity_factor_curve` (0, 3→0, 12→1, 25→1, 26→0, `None`→`None`); `test_stores_daily_rows_for_all_zones`; `test_rerun_creates_no_duplicates` (dues execucions, mateix nombre de files); `test_null_values_are_skipped_not_fatal`; `test_source_down_raises_external_error`.
- [ ] **Step 2:** Executa. Esperat: falla.
- [ ] **Step 3:** Implementa. Una sola crida multi-punt a `api.open-meteo.com/v1/forecast` amb `hourly=wind_speed_100m` i `daily=shortwave_radiation_sum,precipitation_sum,snowfall_sum`, `past_days=7`, `forecast_days=7`; el vent horari es converteix en factor de capacitat i s'agrega per dia. Cabals: `flood-api.open-meteo.com/v1/flood` amb `daily=river_discharge`, `past_days=92` i `forecast_days=7`. Radiació en kWh/m² (MJ ÷ 3,6).
- [ ] **Step 4:** Executa. Esperat: PASS.
- [ ] **Step 5:** Commit `add open-meteo etl`.

### Task 4: ETL de la Generalitat

**Files:**
- Create: `api/app/etl/generalitat.py`
- Test: `api/tests/test_etl_generalitat.py`

**Interfaces:**
- Produces: `def run_generalitat(session, client, *, sleep=...) -> EtlResult`.

- [ ] **Step 1: Tests:** `test_aggregates_registry_by_county_and_tech` (hidràulica i fotovoltaica de l'últim any, mai la suma de tots els anys); `test_wind_farms_split_in_service_vs_planned` (`En servei` → `in_service`; `Autoritzat`, `En tramitació` → `planned`; `Desistit`, `No autoritzat` s'ignoren); `test_unknown_county_counts_as_error_not_dropped`; `test_rerun_is_idempotent`.
- [ ] **Step 2:** Executa. Esperat: falla.
- [ ] **Step 3:** Implementa amb consultes SoQL a `analisi.transparenciacatalunya.cat/resource/<id>.json`: registre `arbg-m6sq` (`$select=comarca,tecnologia,sum(pot_ncia_kw)`, `$where=any=<últim any>`, `$group`), parcs eòlics `dh5g-4nit` (MW per comarca i estat), plantes solars `ggx8-jkp4` (MW per comarca i estat) i autoconsum `2b4s-skfm` (només **nombre d'instal·lacions** per comarca; les unitats de `pot_ncia` no estan verificades). Les comarques es resolen amb `zone_code_for`.
- [ ] **Step 4:** Executa. Esperat: PASS.
- [ ] **Step 5:** Commit `add generalitat etl`.

### Task 5: Executor d'ETL, planificador i endpoints `/etl/*`

**Files:**
- Create: `api/app/etl/runner.py`, `api/app/etl/scheduler.py`, `api/app/routers/etl.py`
- Modify: `api/app/main.py`
- Test: `api/tests/test_etl_runner.py`, `api/tests/test_etl_api.py`

**Interfaces:**
- Produces: `def start_run(session, source: str, request_key: str | None) -> EtlRun` (si la `request_key` ja existeix, torna la mateixa execució); `def execute_run(run_id: int, source: str) -> None` (aplica l'ETL, desa `fetched`, `stored`, `error`, `finished_at` i `status` `success` o `failed`); `build_scheduler() -> AsyncIOScheduler`; rutes `POST /etl/{source}/run` (202 `{run_id}`), `GET /etl/{source}/results`, `GET /etl/{source}/history?page=&limit=`.

- [ ] **Step 1: Tests:** `test_post_run_returns_202_with_run_id`; `test_same_request_key_returns_same_run`; `test_failed_etl_is_recorded_with_error` (la font cau → `status == "failed"`); `test_unknown_source_is_404_with_unified_error`; `test_history_is_paginated`.
- [ ] **Step 2:** Executa. Esperat: falla.
- [ ] **Step 3:** Implementa. L'execució va en segon pla (`BackgroundTasks`) perquè l'API no es bloquegi. El planificador: Open-Meteo cada dia a les 03:00, Generalitat cada setmana; només arrenca si `scheduler_enabled`.
- [ ] **Step 4:** Executa. Esperat: PASS.
- [ ] **Step 5:** Commit `add etl runner, scheduler and etl endpoints`.

### Task 6: Índexs d'anàlisi

**Files:**
- Create: `api/app/analytics/indices.py`
- Test: `api/tests/test_indices.py`

**Interfaces:**
- Produces: `solar_index(ghi_kwh_m2: float | None) -> float | None` (`clamp(x / 7.0)`); `hydro_index(history: list[float], current: float) -> float | None` (percentil, `None` si hi ha menys de 30 punts); `saturation(kw_per_km2: float, p90: float) -> float` (limitat a 0..1); `opportunity(resource: float | None, sat: float) -> float | None` (`resource * (1 - sat)`).

- [ ] **Step 1: Tests:** `test_opportunity_example_from_the_docs` (0,8 i 0,25 donen 0,6; 0,8 i 0,9 donen 0,08); `test_solar_index_clamped_and_none`; `test_hydro_index_percentile`; `test_saturation_clamped`; `test_opportunity_none_when_no_resource`.
- [ ] **Step 2:** Executa. Esperat: falla.
- [ ] **Step 3:** Implementa funcions pures sense accés a la base de dades.
- [ ] **Step 4:** Executa. Esperat: PASS.
- [ ] **Step 5:** Commit `add analytics indices`.

### Task 7: Servei i endpoints analítics

**Files:**
- Create: `api/app/analytics/service.py`, `api/app/routers/analytics.py`
- Modify: `api/app/main.py`
- Test: `api/tests/test_analytics_api.py`

**Interfaces:**
- Consumes: índexs, models, `require_user`.
- Produces: `GET /analytics/ranking?date=&tech=`, `GET /analytics/zones/{id}/timeseries?from=&to=&tech=`, `GET /analytics/zones/{id}/potential-vs-installed?tech=&date=`, `GET /analytics/opportunity-ranking?tech=&date=`, `GET /analytics/pipeline?tech=&date=`, `GET /analytics/summary?date=`; cada resposta té `data` i `data_quality: {complete: bool, missing: list[str], sources: {openmeteo: {latest_day}, generalitat: {latest_year}}}`.

- [ ] **Step 1: Tests** amb la base de dades plena de dades de mostra: `test_ranking_orders_counties_by_index`; `test_opportunity_prefers_low_saturation`; `test_pipeline_lists_planned_projects`; `test_missing_weather_day_marks_data_quality_incomplete`; `test_invalid_tech_and_dates_return_422_unified_error`; `test_summary_has_best_zone_per_tech`.
- [ ] **Step 2:** Executa. Esperat: falla.
- [ ] **Step 3:** Implementa. Saturació = potència instal·lada (registre de l'últim any més plantes `in_service`) per km² normalitzada pel percentil 90 de totes les comarques. L'eòlica surt dels parcs `in_service`. Els projectes `planned` només van a `pipeline`.
- [ ] **Step 4:** Executa. Esperat: PASS.
- [ ] **Step 5:** Commit `add analytics endpoints`.

---

## Part de l'Unai

### Task U1: Docker Compose definitiu i `.env.example`
Serveis `db` (PostgreSQL 16 amb volum), `api` (port 8000) i `web` (nginx, port 8080); l'API espera que la base de dades estigui llesta. `.env.example` amb `DATABASE_URL`, `JWT_SECRET`, `SCHEDULER_ENABLED`, `CORS_ORIGINS`. Prova: `docker compose up` des d'un clon net i `GET /docs` respon 200.

### Task U2: Autenticació i usuaris
`POST /auth/register` (201; 400/409), `/auth/login` (200; 401 idèntic per usuari o contrasenya incorrectes), `/auth/refresh`, `/auth/logout`, `GET/PUT/DELETE /users/{id}`, `GET /users?page=&limit=&role=`, `PUT /users/{id}/role`. Hash amb sal, access token curt, refresc, esborrat lògic. Substitueix els stubs `require_admin` i `require_user`. Proves: registre i login correctes, login amb contrasenya incorrecta, un usuari no pot veure un altre, un no admin no pot llançar un ETL.

### Task U3: `/health`, logs i format d'error
`GET /health` amb l'estat de la base de dades i, per cada font, l'última execució correcta i l'últim error (llegeix `etl_runs`). Middleware amb `request_id` a totes les línies de log JSON, sense contrasenyes ni tokens. Un gestor d'errors únic `{"error": {"code", "message", "request_id"}}`. CORS restringit a `CORS_ORIGINS`.

### Task U4: Web d'usuari
Login i registre; mapa de Catalunya (Leaflet, un cercle per comarca amb el centroide de `zones`) acolorit per `opportunity-ranking`; selector de tecnologia i data; taula de rànquing; pàgina de detall amb la sèrie temporal (Chart.js) i el bloc `data_quality`.

### Task U5: Web d'admin
CRUD d'usuaris, botons per llançar cada ETL amb la seva `run_id`, estat i historial, taula de dades crues, estadístiques d'ús i salut de cada font.

---

## Integració (tots dos, dimecres a la tarda)

- [ ] `docker compose up` des d'un clon net: tot arrenca.
- [ ] Admin llança l'ETL d'Open-Meteo i el de la Generalitat des de la web; les dades surten al rànquing.
- [ ] Escenari de fallada: bloquejar la sortida a una font (o aturar-la) mostra l'ETL com `failed`, la web segueix amb dades guardades i `/health` ho indica.
- [ ] README amb l'ordre d'arrencada i exemples de crides.
- [ ] Repassar el guió de la demo: arrencada, login, mapa, ETL, fallada.

### Task 8: Prova de càrrega i una millora (Otto, dimecres)

**Files:** Create `loadtests/locustfile.py`, `loadtests/README.md`; Modify the analytics service for the improvement.
**Interfaces:** Consumes `GET /analytics/opportunity-ranking` i `GET /analytics/summary`.

- [ ] Locust sobre un endpoint analític i un altre, a **10 i 50 usuaris durant 60 s** cadascun, només contra la nostra plataforma.
- [ ] Desa el rendiment (peticions per segon), la latència mediana i p95 i la taxa d'error de cada execució a `loadtests/README.md`.
- [ ] Identifica el coll d'ampolla i aplica **una millora** (índex a la base de dades o cache de resultats); torna a mesurar i anota les dues sèries de xifres.
- [ ] Commit `add load test and improvement`.

### Task 9: Exemples d'OpenAPI (cadascú els seus, dimecres)

- [ ] Cada endpoint porta `summary`, descripció de les mètriques i un exemple de petició i de resposta (`responses` i `openapi_extra`), visibles a `/docs`.
- [ ] Commit `document endpoints with examples`.

## Fora d'aquesta fase (del 18 al 21)

**Només** el mòdul E (gRPC), l'informe i les diapositives. La resta, inclosa la prova de càrrega i els exemples d'OpenAPI, és abans de dijous (decisió de l'equip del 15 de desembre).

## Self-review

- **Cobertura:** mòduls A (T3, T4, T5), B (U2, T7), C (U4, U5), D (U1), N1 (T2, T5, U3), N3 (U3, proves a cada tasca). Els 10 tests: T1 (1), T2 (5), T3 (5), T4 (4), T5 (5), T6 (5), T7 (6) i els d'autenticació de l'U2 en superen de sobres els 10.
- **Consistència de tipus:** `EtlResult`, `get_json`, `upsert`, `zone_code_for` i `require_admin` s'usen amb el mateix nom a totes les tasques.
- **Proporció:** el pla és més curt que el codi que descriu.
