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

La web té dues parts: la d'**usuari** i el **panell d'administració**. Està en català i s'adapta a mòbil.

**Web d'usuari.** Després d'entrar o de registrar-se (figura 8), l'usuari arriba a l'**atles** (figura 9). És un mapa 3D de
Catalunya sobre el **relleu real** (model d'elevació obert), que es pot moure, fer zoom i girar. Cada comarca té una
**columna i una cortina que s'alcen fins a la puntuació triada** (oportunitat, recurs o ja construït) i es pinta amb el mateix
color; tot el que no és Catalunya es mostra en gris perquè les 43 comarques destaquin. Es pot triar la tecnologia (figura 10,
vista eòlica, amb turbines), fer clic a una comarca i veure'n la targeta amb la puntuació de cada tecnologia (figura 11), i
obrir la **pàgina de la comarca** (figura 12) amb el clima, les instal·lacions i el botó per seguir-la. També hi ha un **resum**
de Catalunya, el **rànquing** (figura 16) amb un gràfic que posa al mateix lloc el recurs i la saturació i una taula que es pot
ordenar i cercar, els **projectes en tràmit** i les **comarques seguides** amb alertes. La navegació és una barra lateral (al mòbil,
una barra inferior), amb tema clar i fosc i cerca ràpida amb **Ctrl+K**. Els gràfics són propis (SVG, sense llibreries).

Per què un mapa així: volíem que la pregunta es pogués respondre d'un cop d'ull. Com que l'alçada és la puntuació, el
mapa és alhora el gràfic. La marca fa servir la **senyera** i un color per a cada tecnologia (ambre per al sol,
verd per al vent i blau per a l'aigua).

**Panell d'administració.** L'administrador gestiona els **usuaris** (crear, editar, canviar el rol, desactivar,
esborrar; figura 13), llança les **càrregues** i en veu el progrés en directe i l'historial (figura 14), consulta les
**dades en brut** i veu les **estadístiques d'ús** i l'estat de cada font externa (figura 15).

**Figures 8 a 16** (captures a `docs/informe/img/`): 8 entrada (`fig-08-entrada.png`), 9 atles, 10 atles en mode eòlic, 11 targeta de
comarca, 12 pàgina de comarca, 13 admin usuaris, 14 admin càrregues, 15 admin ús, 16 rànquing. *(La 15 convé tornar-la a fer després
d'un ús real, perquè el gràfic per hores es vegi ple.)*
