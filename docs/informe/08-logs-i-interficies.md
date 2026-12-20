# 8 · Logs i interfícies

**Propietaris:** Unai (8.1 logs) i Otto (8.2 interfícies). **Extensió:** 2,5 pàgines.

## 8.1 Estratègia de logs

Els dos serveis escriuen **un objecte JSON per línia** a la sortida estàndard, que Docker recull
(`docker compose logs`). Cada línia porta la marca de temps, el nivell, el servei, el mòdul i un **`request_id`**.

- **Una petició, un identificador.** Un *middleware* de l'API dona un `request_id` a cada petició, o fa servir el de
  la capçalera `X-Request-ID` si el client n'envia un, i el retorna a la resposta. Totes les línies de log
  d'aquella petició el porten. A més, l'API l'envia a la ingestió com a metadada gRPC, de manera que **la mateixa
  petició es pot seguir pels dos serveis**. Les càrregues programades en reben un de propi (`etl-…`).
- **Cap secret als logs.** Un filtre emmascara contrasenyes, tokens i capçaleres d'autorització abans d'escriure
  (ho comprova un test), i el log d'accés no guarda el cos de les peticions. Vam cercar als logs de la demo la
  contrasenya de l'admin, el secret JWT, el secret intern i qualsevol token: **0 coincidències** en totes les línies.
- **Log d'accés.** Una línia per petició amb mètode, ruta (la plantilla, `/etl/{source}/run`, no l'URL amb dades),
  estat, durada i usuari.
- **Estadístiques d'ús.** Les mateixes dades es guarden a la taula `request_log` per al panell d'ús. S'hi escriuen
  **per lots cada 2 segons** des d'un fil de fons, perquè cap petició hagi d'esperar una escriptura extra. Les files
  de més de 30 dies s'esborren soles.

**Quadre de codi 3.** Una càrrega manual seguida pel seu `request_id` a l'API i a la ingestió (log real del 20/12/2026,
camps retallats).

```json
{"ts": "19:21:06.501", "level": "INFO", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "etl run queued", "run_id": "8a6a7763…", "source": "icaen"}
{"ts": "19:21:06.502", "level": "INFO", "service": "api", "request_id": "demo-informe-20dec-0001", "message": "request", "method": "POST", "path": "/etl/{source}/run", "status": 202, "duration_ms": 9.99, "user_id": 1}
{"ts": "19:21:06.503", "level": "INFO", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "etl run started", "run_id": "8a6a7763…", "source": "icaen"}
{"ts": "19:21:06.779", "level": "INFO", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "external call ok", "status": 200, "attempt": 1, "url": "…/resource/dh5g-4nit.json"}
{"ts": "19:21:07.608", "level": "WARNING", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "external call failed", "attempt": 1, "retryable": false, "url": "…/resource/2b4s-skfm.json", "error": "icaen answered HTTP 403 …"}
{"ts": "19:21:07.613", "level": "ERROR", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "etl step failed", "step": "self_consumption"}
{"ts": "19:21:09.440", "level": "INFO", "service": "ingestion", "request_id": "demo-informe-20dec-0001", "message": "etl run finished", "status": "partial", "fetched": 1710, "stored": 1704, "errors": 1}
```

La mostra ensenya les dues coses de l'apartat: la petició passa de l'API a la ingestió amb el mateix identificador,
i el 403 de l'autoconsum (secció 6.4) queda registrat com a no reintentable (`retryable: false`). La resta de la
càrrega continua.

## 8.2 Interfícies (Otto)

- **Web d'usuari**: registre i entrada, atles amb alçada i color segons la puntuació, rànquing, pàgina de comarca,
  comarques seguides amb alertes, perfil. Explicar la idea del mapa en 3–4 línies.
- **Panell d'admin**: usuaris (CRUD), càrregues amb progrés en directe i historial, dades en brut, ús i estat de les fonts.
- **Captures** (figures 8 a 15): entrada, atles, atles en mode eòlic, targeta de comarca, pàgina de comarca,
  admin usuaris, admin càrregues, admin ús. Cada una amb una frase que expliqui què es veu.
- Una frase sobre **el disseny**: senyera com a marca, colors per tecnologia, tot en català i amb moviment reduït.

## Figures suggerides

- Figures 8–15: captures finals (tasca O6).
