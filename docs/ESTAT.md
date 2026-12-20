# Estat del projecte (15/12/2026) respecte a l'enunciat

> **Pla final de l'equip (20–23/12): [PLA-TREBALL.md](PLA-TREBALL.md)** · Guió de la presentació: [GUIO-PRESENTACIO.md](GUIO-PRESENTACIO.md)

Base: plataforma de l'Unai (`backend/`, `web/`, gRPC, auth, tests). S'hi ha portat del
codi d'en Otto: saturació amb el percentil 90, l'escenari de fallada de fonts i els
exemples de resposta d'OpenAPI (capturats d'una execució real). El primer disseny
(`api/`) queda a l'historial i a la branca `feature/data-and-analytics`.

## Requisits de l'enunciat

| Requisit | Estat | On |
|---|---|---|
| A1 dues APIs diferents, límits i termes | Fet (Open-Meteo + ICAEN). **Falta**: apuntar límits i condicions d'ús a l'informe | `docs/analytics.md` |
| A2 ETL idempotent, rate limit, log de runs, asíncron i planificat | Fet | `backend/wpw/ingestion/` |
| A3 `POST /etl/{source}/run`, `/results`, `/history` (admin) | Fet | `routers/etl.py` |
| B1 JWT access+refresh, rols, hash amb sal, 401 indistingible | Fet (bcrypt, rotació, 7 endpoints d'usuaris) | `routers/auth.py`, `users.py` |
| B2 >=5 endpoints analítics, >=3 creuats, filtres, dades absents, error únic, OpenAPI amb exemples | Fet (7 endpoints, 5 creuats; exemples afegits) | `routers/analytics.py`, `examples.py` |
| C1 web d'usuari: registre, resums, gràfics superposats | Fet (atles, resum, rànquing, pipeline, fitxa de comarca, favorits; cerca Ctrl+K; gràfics SVG propis) | `web/public/js/views/`, `charts.js` |
| C2 web d'admin: usuaris CRUD, dades en brut, ETL, ús i salut de fonts | Fet (provar a mà) | `web/public/js/views/admin.js` |
| D una comanda documentada | Fet (`./start.sh` o `docker compose up --build`) | `README.md` |
| N1 timeout, reintents amb backoff, degradació, `/health`, escenari de fallada | Fet i assajat | `docs/failure-demo.md` |
| N2 test de càrrega, 2 nivells, >=60 s, millora abans/després | Fet (xifres de l'Unai; no reexecutat) | `loadtest/` |
| N3 sense secrets, validació, CORS, logs JSON amb request id, >=10 tests | Fet (77 tests a tres nivells: SQLite, PostgreSQL i prova de fum de la pila; en producció es refusen els secrets per defecte) | `backend/tests/` |
| Opcionals: circuit breaker, rate limit, CI, SSE, rotació de refresh | Fets tots | |
| Mòdul E (gRPC): proto, StartRun/GetRun/WatchRun, idempotència, deadlines, mapa d'estats, secret, mesura del cost | Fet | `proto/`, `docs/architecture.md`, `loadtest/results` |
| Mòdul F (quàntic) | No es fa (opcional) | |

## Que falta de debò

1. **Informe PDF (10 punts)**, tot per fer: resum, arquitectura i alternatives descartades,
   APIs amb límits, model de dades i fórmules, documentació de l'API, resiliència i
   resultat de l'escenari de fallada, test de càrrega, logs amb mostres, captures de les
   webs, informe d'ús d'IA amb prompts, secció del mòdul E (guany/cost i mesura del salt
   gRPC), guia de desplegament i **hores de cada membre per mòdul**. Base: `docs/*.md`.
2. **Diapositives (10 min + 3 de preguntes, tots dos parlen)**: demo en viu, ingestió
   real multi-API, resultats per usuari, escenari de fallada, `WatchRun` en directe.
3. **Completar `docs/ai-usage.md`** amb els prompts reals i una valoració pròpia (ara és plantilla).
4. **Provar a mà** el panell d'admin (CRUD d'usuaris, ETL en directe, ús) i les alertes de favorits.
5. **Escenari A** (`docker compose stop ingestion`) no assajat en aquesta màquina.
6. **Repo**: l'historial ha de mostrar feina dels dos membres (hi és: Otto 21+ commits, Unai 2);
   convé que l'Unai faci commits propis (revisió, ajustos, docs) abans del 21/12.
7. **Defensa**: tots dos han de saber explicar tot el sistema, també el codi escrit amb IA.
8. **Opcional**: acabat isomètric de la web (Fase B).

## Limitacions que cal reconèixer a l'informe
- Hidro: potencial = cabal absolut del riu principal; Montsià i Terra Alta surten primeres
  pel pas de l'Ebre (no és mini-hidràulica). Vent a 10 m (subestima l'alçada de rotor).
- Solar: pot sortir baix per a plantes grans posteriors al 2023.
- Puntuacions relatives a Catalunya; no és un estudi d'inversió.

## Nota Docker (snap + AppArmor)
Si `docker stop/kill` o recrear un contenidor existent diu `permission denied`, és
AppArmor del Docker de snap, no el projecte. Possible arreglament (no provat aquí):
`sudo aa-remove-unknown` o reiniciar Docker. Mentrestant, un `COMPOSE_PROJECT_NAME`
nou i uns altres ports eviten haver d'aturar res.
