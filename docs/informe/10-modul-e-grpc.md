# 10 Mòdul E: servei gRPC intern

Vam separar la capa d'ingestió en un servei propi. L'API REST manté els seus endpoints, però per darrere parla amb
la ingestió per **gRPC**, que és com un telèfon intern entre dos programes, amb un guió fix i tipat.

## 10.1 Contracte (E1)

El contracte és un fitxer `.proto` **versionat** dins el repositori: `proto/wpw_proto/ingestion/v1/ingestion.proto`
(paquet `wattperweather.ingestion.v1`). El codi Python dels dos costats es **genera en construir la imatge**
(`scripts/gen_proto.sh`) i no està al repositori, així que ningú l'edita a mà. Té cinc crides:

| Crida | Tipus | Què fa |
|---|---|---|
| `StartRun` | unària | Comença una càrrega d'una font. Porta una **clau del client** (`request_key`): repetir-la retorna la mateixa càrrega, sense començar-ne una altra |
| `GetRun` | unària | Estat d'una càrrega |
| `GetLatestRun` | unària | Última càrrega d'una font (per a `/etl/{font}/results`) |
| `WatchRun` | ***server streaming*** | Envia el progrés d'una càrrega a mesura que passa: registres llegits, desats, errors i si ha acabat |
| `GetStatus` | unària | Estat del servei i de cada font (circuit, si hi ha una càrrega en marxa, propera càrrega), per a `/health` |

La idempotència es garanteix a la base de dades: la clau és única a `etl_runs`. Per això, encara que arribin dues
peticions iguals alhora, només se'n crea una.

## 10.2 Comportament (E2)

- **Els endpoints A3 continuen igual** (`/etl/{font}/run`, `/results`, `/history`), ara amb el servei gRPC al darrere.
  El panell d'admin mostra el progrés de `WatchRun`: l'API rep el *stream* gRPC i el reenvia al navegador amb
  **Server-Sent Events** (`/etl/runs/{id}/events`). Així es veu la barra de progrés en directe.
- **Cada crida té un *deadline***: 3 s per defecte, i el temps de la càrrega sencera per a `WatchRun`.
- **Els estats gRPC es tradueixen a HTTP en un sol lloc** (`wpw/api/grpc_client.py`, taula 9).
- **La ingestió no és accessible des de fora.** És a la xarxa interna de Docker i no publica cap port. L'API s'hi
  autentica amb un **secret compartit** que s'envia com a metadada (`x-internal-token`) i que es llegeix d'una
  variable d'entorn. També s'hi envia el `x-request-id`, que permet seguir una petició pels dos serveis (secció 8.1).
- **Si la ingestió cau**, l'API continua servint les dades desades i `/health` diu que el servei no està disponible.
  Ho vam fer servir com a escenari de fallada A (secció 6.2).

**Taula 9.** Traducció d'estats gRPC a HTTP.

| Estat gRPC | HTTP | Quan passa |
|---|---|---|
| `INVALID_ARGUMENT` | 400 | Font o clau no vàlides |
| `NOT_FOUND` | 404 | La càrrega o la font no existeixen |
| `FAILED_PRECONDITION`, `ALREADY_EXISTS` | 409 | Ja hi ha una càrrega d'aquella font en marxa |
| `RESOURCE_EXHAUSTED` | 429 | La ingestió està saturada |
| `UNAUTHENTICATED`, `PERMISSION_DENIED` | 502 | Els secrets dels dos serveis no coincideixen (error de configuració nostre, no del client) |
| `UNAVAILABLE` | 503 | La ingestió no respon |
| `DEADLINE_EXCEEDED` | 504 | La ingestió triga massa |
| Qualsevol altre | 502 | Error inesperat de la ingestió |

**Figura 17.** Seqüència d'una càrrega manual: admin → API → gRPC → ingestió → base de dades, i el progrés de tornada
per `WatchRun` i SSE. *(`img/fig-17-sequencia-grpc.png`)*

![Figura 17](img/fig-17-sequencia-grpc.png)

Hi ha **tests d'integració** que engeguen un servidor gRPC real dins la prova i hi connecten l'API de veritat, sense
simulacions. Comproven la càrrega idempotent de punta a punta, que l'SSE reenvia el `WatchRun`, que un secret
incorrecte es rebutja i que, amb el servidor aturat, la petició dona 503 i es llegeix la base de dades.

## 10.3 Què hi guanyem i què costa (E3)

**Hi guanyem:**

- **Desplegar i escalar per separat.** Una càrrega pesada no comparteix procés amb les consultes dels usuaris, i
  la ingestió es pot reiniciar sense tocar l'API.
- **Un contracte tipat i versionat.** Si un costat canvia un camp, el codi generat no encaixa i ho veiem en construir
  la imatge, no en producció.
- **Streaming.** `WatchRun` envia el progrés quan passa, sense que l'API hagi de preguntar cada segon.

**Ens costa:**

- **Un procés més** per arrencar, vigilar i configurar (el secret compartit).
- **Un salt de xarxa** a cada crida (mesurat a continuació).
- **Un mode de fallada nou**: la ingestió pot caure sola. Per això l'API llegeix resultats i historial de la base de
  dades si gRPC no respon, i després d'un reinici refà el canal sola.

## 10.4 Mesura del salt (E3)

Vam mesurar la mateixa operació (resultat de l'última càrrega d'una font) per dos camins: a través de la ingestió
per gRPC (`?transport=grpc`) i llegint directament la base de dades (`?transport=db`). Ho vam fer amb els mateixos
usuaris i a la mateixa prova de Locust del 20/12/2026 (taula 9b).

**Taula 9b.** Cost del salt gRPC.

| Usuaris | Camí | Peticions | Peticions/s | Mediana | p95 | Errors |
|---:|---|---:|---:|---:|---:|---:|
| 10 | directe a la base de dades | 966 | 16,3 | 7 ms | 13 ms | 0 % |
| 10 | per gRPC | 942 | 15,9 | 8 ms | 16 ms | 0 % |
| 50 | directe a la base de dades | 4.787 | 81,0 | 3 ms | 6 ms | 0 % |
| 50 | per gRPC | 4.879 | 82,6 | 4 ms | 7 ms | 0 % |

El salt costa **1 ms de mediana i entre 1 i 3 ms de p95**, el mateix que vam mesurar el 15/12. Comparat amb una
càrrega (de segons a minuts), és molt poc. El cost que importa de veritat és el mode de fallada nou, i per això el
vam fer servir com a escenari de la demo.
