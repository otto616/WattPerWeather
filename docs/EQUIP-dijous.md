# WattPerWeather: què cal fer abans de dijous 17 (per a l'Unai)

Document de treball per als dos membres de l'equip. Està escrit perquè l'Unai pugui llegir-lo i començar sense preguntar res. Si alguna cosa no quadra, es discuteix i s'actualitza aquest fitxer.

**Data clau:** la revisió amb el **sistema funcionant** és el **dijous 17 de desembre**. Avui és dimarts 15. Tenim dimarts i dimecres per construir, i dimecres a la tarda per ajuntar-ho i assajar.

> Penalització si no ho tenim: fins a **-4 punts**. I el bonus del mòdul E només compta si això passa la revisió.

---

## 1. La idea en una frase

Una web que mostra, per a cada una de les **43 comarques de Catalunya**, on compensa més posar **plaques solars, molins de vent o minihidràuliques**, creuant el recurs natural (Open-Meteo) amb el que ja hi ha instal·lat o previst (dades obertes de la Generalitat, ICAEN).

Resum de l'arquitectura: `web` (nginx) → `api` (FastAPI) → `db` (PostgreSQL), i dins l'API hi ha els ETL que carreguen les dues fonts. Tot arrenca amb `docker compose up`.

## 2. La visió de la web (on volem arribar)

Una web **molt interactiva, amb l'estil isomètric del logo**.

**El logo ens marca l'estil:** una làmina isomètrica de Catalunya amb les comarques separades i pintades amb les barres de la senyera (vermell i groc), sobre una plataforma clara amb quadrícula. Al damunt hi ha aerogeneradors, plaques solars, una presa amb aigua, núvols, un sol, un llamp i uns petits circuits que ho connecten. Colors plans, línies netes, sensació de "maqueta".

**Com ho volem a la web:**
- Un **mapa isomètric de Catalunya** que es pot **arrossegar i ampliar**, amb les comarques com a "rajoles".
- A cada comarca, les **instal·lacions** com a icones petites: aerogeneradors, plaques i preses, més o menys grans segons la potència.
- Les comarques **s'il·luminen** segons la puntuació d'oportunitat de la tecnologia triada.
- Un **menú lateral** amb la resta de coses: rànquings, filtres de tecnologia i data, detall d'una comarca, gràfics i, per a l'admin, la gestió.
- Més endavant afegirem i afinarem coses.

**Important, per no arriscar dijous:** la web bonica és la *segona fase*. Dijous el que compta és que **funcioni** tot el que demana l'enunciat. Per això fem la web en dues fases:

| Fase | Què | Quan |
|---|---|---|
| **A. Funcional** | Mapa que es pot arrossegar i ampliar amb les comarques (cercles o polígons simples), menú lateral, rànquing, detall, login i admin | **Fins a dijous** |
| **B. Isomètrica i polida** | Transformació isomètrica, icones d'instal·lacions, animacions i estil del logo | Del 18 al 21, si hi ha temps |

Això vol dir que la fase A s'ha de dissenyar **ja pensant en la B**: el mapa ha d'estar fet amb SVG, perquè després es pugui inclinar amb una transformació isomètrica (per exemple `rotateX(60deg) rotateZ(-45deg)`) i les icones es puguin posar al damunt sense reescriure res.

> **A trobar per l'Unai:** un fitxer **GeoJSON amb els límits de les comarques**. Pistes (no verificades): els límits administratius de l'ICGC o el catàleg de dades obertes de la Generalitat. Si no el troba aviat, fem servir cercles als centroides (ja són a `api/app/data/zones.py`) i ho deixem per a la fase B.

---

## 3. Què demana l'enunciat per dijous i qui ho fa

| # | Què | Qui |
|---|---|---|
| 1 | `docker compose up` arrenca tot des d'un clon net | **Unai** (base feta per Otto) |
| 2 | Registre, login, renovació de sessió, rols, gestió d'usuaris | **Unai** |
| 3 | `/health`, logs JSON amb `request_id`, format d'error únic, CORS restringit | **Unai** |
| 4 | Base de dades de zones, clima, capacitat i execucions d'ETL | **Otto** |
| 5 | Els dos ETL (Open-Meteo i Generalitat), idempotents, amb registre i planificats | **Otto** |
| 6 | Endpoints `/etl/{source}/run`, `/results`, `/history` | **Otto** |
| 7 | Els 6 endpoints analítics (4 creuen les dues fonts), amb `data_quality` | **Otto** |
| 8 | Timeouts, reintents amb backoff i dades guardades si una font cau | **Otto** |
| 9 | Web d'usuari: mapa, rànquing, detall, login | **Unai** |
| 10 | Web d'admin: usuaris, llançar ETL, estat i historial, estadístiques | **Unai** |
| 11 | Unir-ho, README, assaig de la demo i de l'escenari de fallada | **Tots dos** |

| 12 | Prova de càrrega amb Locust (2 endpoints, 10 i 50 usuaris, 60 s) i **una millora** mesurada abans i després | **Otto** |
| 13 | **Almenys 10 proves automàtiques** (autenticació, un ETL amb l'API externa simulada, dos endpoints analítics) | **Cadascú les seves** |
| 14 | Exemples de petició i resposta a OpenAPI dels endpoints | **Cadascú els seus** |

**Decisió de l'equip (15 de desembre):** tot l'anterior es fa **entre avui i demà (dimecres 16)**. **Només el mòdul E (gRPC) queda per al 18-21**, juntament amb l'informe i les diapositives, que s'entreguen el 21.

---

## 4. La part de l'Otto (ja en marxa)

Branca `feature/data-and-analytics`. Fet fins ara: esquelet, models, taula de les 43 comarques, client HTTP resilient. En curs: ETL, executor i endpoints d'ETL, anàlisi.

**Lloc on viu el codi:** `api/app/`
- `data/zones.py`: les 43 comarques (codi, nom, lat, lon, àrea) i els punts de riu.
- `db/models.py`: taules `zones`, `weather_daily`, `river_discharge`, `installed_capacity`, `etl_runs`.
- `clients/http.py`: crides externes amb timeout i reintents.
- `etl/`, `routers/etl.py`, `analytics/`, `routers/analytics.py`: ETL i anàlisi (en construcció).

**Els codis de comarca són "slugs"**, per exemple `segria`, `baix-ebre`, `val-d-aran`. Fes-los servir tal qual a la web.

### Endpoints que l'Otto exposarà (per a la web)

Tots els analítics tornen `{"data": ..., "data_quality": {...}}`. Les formes exactes es veuran a `/docs` quan arrenqui l'API; poden canviar una mica, no pas els noms.

| Endpoint | Per a què serveix a la web |
|---|---|
| `GET /analytics/ranking?date=&tech=` | Rànquing de recurs per comarca |
| `GET /analytics/opportunity-ranking?date=&tech=` | **El del mapa**: puntuació d'oportunitat per comarca |
| `GET /analytics/zones/{codi}/timeseries?from=&to=&tech=` | Gràfic d'una comarca al llarg del temps |
| `GET /analytics/zones/{codi}/potential-vs-installed?tech=&date=` | Detall: recurs contra instal·lat |
| `GET /analytics/pipeline?tech=&date=` | Projectes en tràmit (nuvolets al mapa) |
| `GET /analytics/summary?date=` | Resum de Catalunya |
| `POST /etl/{source}/run` | Botó de l'admin (202 i `run_id`). Fonts: `openmeteo`, `generalitat` |
| `GET /etl/{source}/results` i `/history?page=&limit=` | Estat i historial a l'admin |

`tech` és `solar`, `wind` o `hydro`. `date` en format `YYYY-MM-DD`.

**`data_quality`** diu si el resultat és complet, què hi falta i fins quan arriben les dades de cada font. Mostreu-ho a la web (per exemple una etiqueta "dades fins al 2023").

### Com ho enganxa l'Unai amb l'autenticació

A `api/app/deps.py` hi ha dos *stubs* provisionals: `require_admin()` i `require_user()`, que ara deixen passar tothom. **L'Unai els substitueix** per la validació real del JWT i dels rols, sense tocar els routers: ja hi estan connectats.

---

## 5. La part de l'Unai, amb criteris d'acceptació

### U1. Docker Compose definitiu
- `docker-compose.yml` ja té una base (`db`, `api`, `web`). Deixa-la definitiva.
- `.env.example` complet (afegeix `JWT_SECRET`). **Mai un `.env` real al repo.**
- **Està bé quan:** des d'un clon net, `cp .env.example .env && docker compose up` deixa `http://localhost:8000/docs` i `http://localhost:8080` funcionant.

### U2. Autenticació i usuaris
- `POST /auth/register` (201; errors 400 i 409), `/auth/login` (200; **401 igual** si l'usuari no existeix o la contrasenya és incorrecta), `/auth/refresh`, `/auth/logout`.
- `GET`, `PUT`, `DELETE /users/{id}` (propi o admin; esborrat lògic), `GET /users?page=&limit=&role=` i `PUT /users/{id}/role` (només admin).
- Contrasenyes amb **hash i sal**; token d'accés curt i token de refresc.
- Substitueix `require_admin` i `require_user`.
- **Està bé quan:** un usuari normal no pot veure els altres ni llançar un ETL, i un admin sí. Hi ha proves per a això.

### U3. `/health`, logs i errors
- `GET /health`: estat de la base de dades i, per cada font, l'última execució correcta i l'últim error (llegeix `etl_runs`).
- Middleware amb **`request_id`** a totes les línies de log, en **JSON**, **sense contrasenyes ni tokens**.
- Format d'error únic: `{"error": {"code": "...", "message": "...", "request_id": "..."}}`.
- CORS restringit a `CORS_ORIGINS`.

### U4. Web d'usuari (fase A)
- Login i registre.
- **Mapa SVG que s'arrossega i s'amplia**, amb una peça per comarca (polígon o cercle) acolorida per `opportunity-ranking`. Selector de tecnologia i de data.
- **Menú lateral**: rànquing, filtres i detall.
- Detall de comarca: gràfic de la sèrie temporal i la `data_quality`.
- **Està bé quan:** entres, tries "solar", veus el mapa acolorit i un rànquing, fas clic a una comarca i veus el detall.

### U5. Web d'admin
- CRUD d'usuaris i canvi de rol.
- Botons per llançar cada ETL, amb el seu `run_id`, estat i historial.
- Dades crues, estadístiques d'ús i salut de cada font.

---

## 6. Com treballem amb Git

- **Una branca per persona**: l'Otto, `feature/data-and-analytics`; l'Unai, `feature/web-and-auth` (o la que vulgui). **No treballem directament a `main`.**
- Commits petits i amb missatge clar. **L'historial ha de mostrar la feina dels dos**, i l'enunciat ho valora.
- Els fitxers estan separats perquè no ens trepitgem: l'Unai toca `web/`, `docker-compose.yml`, `.env.example`, `deps.py` i els routers `auth`, `users` i `health`; l'Otto toca `data/`, `db/`, `clients/`, `etl/`, `analytics/` i els routers `etl` i `analytics`.
- Si tens dubte sobre un fitxer compartit (`main.py`, `db/models.py`), avisa abans de canviar-lo.

### Executar el codi de l'Otto en local

```bash
python3 -m venv .venv
.venv/bin/pip install -r api/requirements.txt
.venv/bin/pytest api -q        # han de passar totes
```

## 7. Calendari

| Quan | Otto | Unai |
|---|---|---|
| **Dt 15 (avui)** | Models, client HTTP, ETL, executor i `/etl/*` | U1 (Compose), U2 (auth) i U3 (`/health`, logs, errors) |
| **Dc 16 matí** | Anàlisi i els 6 endpoints; prova de càrrega i millora | Mapa i rànquing (U4); les seves proves |
| **Dc 16 tarda** | Exemples d'OpenAPI i les seves proves | Admin (U5); **tots dos**: ajuntar-ho |
| **Dc 16 vespre** | **Assaig de la demo**, incloent l'escenari de fallada (apagar una font) | |
| **Dj 17** | Revisió | |
| **Dv 18 – Dl 21** | Mòdul E (gRPC), informe i diapositives | |

Va molt just: si alguna cosa no hi cap, ho diem aviat i decidim què es retalla (el primer en caure és l'acabat isomètric de la web, la fase B).

## 8. Preguntes obertes (decidir aviat)

- **Confirmar amb el professor** el canvi de parell d'APIs: ara és Open-Meteo + Generalitat (es va registrar amb REData).
- **"Recordatoris"**: al document del seguiment vam posar "recordatoris" a la web. No és un requisit. Decidim si es fa o es treu del discurs.
- **GeoJSON de comarques**: a trobar (veure l'apartat 2).

## 9. Els requisits de l'enunciat que no es poden oblidar

- Timeouts explícits i reintents amb backoff a les crides externes (**no** reintentar errors 4xx).
- Si una font cau, l'API serveix les dades guardades i diu quina edat tenen.
- Entrada validada, CORS restringit, **cap secret al repo**.
- Almenys **10 proves automàtiques** (autenticació, un ETL amb l'API externa simulada, dos endpoints analítics).
- Una sola comanda per arrencar el projecte.

El pla tècnic detallat de l'Otto és a `docs/superpowers/plans/2026-12-15-wattperweather-thursday.md`.

---

## 10. Estat de la part de l'Otto (dimarts 15, vespre)

**Fet i amb proves (72 passant):** esquelet, models, taula de **43 comarques** (el Lluçanès s'ha afegit: les dades de la Generalitat el tenen), client HTTP amb reintents, ETL d'Open-Meteo i de la Generalitat, executor i planificador, endpoints `/etl/*`, els 6 endpoints analítics amb `data_quality`, prova de càrrega amb una millora (memòria cau) i exemples d'OpenAPI.

**Provat amb dades reals** (les dues APIs de veritat, sobre PostgreSQL i SQLite): els dos ETL acaben bé i els rànquings tenen sentit.

**Perquè ho puguis fer servir, Unai:**
- Arrenca l'API: `docker compose up` i obre `http://localhost:8000/docs`. Allà hi ha tots els endpoints amb exemples de resposta.
- Carrega dades: `curl -X POST http://localhost:8000/etl/openmeteo/run` i `.../generalitat/run` (tarden uns segons). Abans de res el mapa no tindrà dades.
- Els codis de comarca són *slugs* (`segria`, `val-d-aran`, `llucanes`...). El centroide i l'àrea de cadascuna és a `api/app/data/zones.py`.

**Coses que has de saber:**
- ⚠️ **Ara mateix `/etl/*` i `/analytics/*` NO estan protegits**: `require_admin` i `require_user` (`api/app/deps.py`) són *stubs* que deixen passar tothom. Fins que no feu la U2, no exposeu el servei fora de la vostra màquina.
- Els errors 404 de l'ETL surten amb el format per defecte de FastAPI (`{"detail": ...}`) fins que no feu el format d'error únic de la U3.
- El rànquing de la comarca depèn de la data: l'API té dades de 7 dies enrere fins a 7 endavant. Fes servir la data d'avui.
- **Docker a la màquina de l'Otto no pot aturar contenidors** (`permission denied`, sembla el Docker *snap* amb AppArmor). A la teva màquina probablement funcionarà bé.
- A la web, enllaça el mapa amb `GET /analytics/opportunity-ranking?date=...&tech=solar|wind|hydro`. Cada fila porta `zone`, `resource_index`, `saturation` i `opportunity`.

**Actualitzat (dimarts 15, nit):** 
- Els punts de riu s'han mogut a la cel·la amb més cabal (abans 6 de 16 donaven gairebé 0) i `init_db` els sincronitza sola en bases de dades antigues.
- Una execució d'ETL que queda "running" quan l'API es reinicia es marca com a "failed" en arrencar.
- L'escenari de fallada de la demo està assajat: veure `docs/DEMO-fallada.md` i `docker-compose.fail.yml`.
- Hi ha un `README.md` a l'arrel amb com arrencar-ho. L'Unai l'amplia quan tingui la web.
- 77 proves passant.
