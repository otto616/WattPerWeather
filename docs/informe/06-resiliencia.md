# 6 Resiliència i escenari de fallada

La plataforma depèn de serveis que no controlem. L'objectiu és que **continuï funcionant quan les fonts no
funcionen** i que digui clarament què passa.

## 6.1 Estratègia

Totes les crides a fonts externes passen per un sol client (`wpw/ingestion/http_client.py`). La taula 6 en resumeix
les mesures.

**Taula 6.** Mesures de resiliència.

| Mesura | Com ho fem |
|---|---|
| Temps màxim | Cada crida té un *timeout* explícit de 20 s |
| Reintents | Els errors temporals (temps esgotat, error de connexió, 5xx i 429) es tornen a provar fins a **4 intents**, amb **espera creixent** (exponencial amb una part aleatòria). Si la font envia `Retry-After`, el respectem. Els altres 4xx **no es reintenten**: tornar a demanar una cosa mal feta no l'arregla |
| Ritme | Pauses entre peticions per no passar del límit de cada font (secció 3) |
| *Circuit breaker* | Després de 3 fallades seguides d'una font, la deixem de cridar 5 minuts i responem amb les dades desades. Passat aquest temps, es fa **una sola crida de prova**: si va bé, es torna a obrir el pas |
| Pas a pas | Cada càrrega té passos (un per conjunt de dades). Si un falla, els altres continuen i la càrrega queda `partial`; mai s'esborra el que ja hi havia |
| Degradació | L'API només llegeix la base de dades; cada resposta porta l'antiguitat de les dades (`data_quality`) |
| `/health` | Estat de la base de dades, del servei d'ingestió i de cada font: últim èxit, últim error, estat del circuit i antiguitat |
| Recuperació | Si la ingestió es reinicia, les càrregues que es van quedar a mitges es tanquen com a fallides; l'API refà la connexió gRPC sola |

Un *circuit breaker* funciona com el diferencial de casa: si una font falla una vegada i una altra, és millor
"tallar el corrent" una estona que continuar esperant-la a cada petició.

## 6.2 Escenari A: s'atura el servei d'ingestió

Ho vam assajar el 20/12/2026 amb la versió final i dades reals (`docker compose stop ingestion`). El resultat és a la
taula 6a i la figura 5.

**Taula 6a.** Escenari A.

| Comprovació | Resultat |
|---|---|
| `GET /health` | `degraded`; ingestió `unavailable`; base de dades `up` |
| Web | Banner groc: "Mode degradat: el servei de càrrega no respon. Es mostren les dades desades, amb la seva antiguitat." |
| `GET /analytics/opportunity-ranking` | **200** en 24 ms, amb l'antiguitat de cada font |
| `GET /etl/icaen/results` | **200**, `served_from: "database"` (la crida gRPC falla i l'API llegeix la base de dades) |
| `POST /etl/icaen/run` | **503** amb el format d'error comú i el `request_id` |
| Recuperació | `docker compose start ingestion`: en **0,6 s** `/health` torna a estar `ok` |

**Figura 5.** Panell de càrregues amb el servei d'ingestió aturat: banner de mode degradat i servei "no disponible".
*(`img/fig-06a-fallada-ingestio.png`)*

![Figura 5](img/fig-06a-fallada-ingestio.png)

Hi va haver un efecte que no havíem previst i que es pot explicar a la demo. Quan vam aturar el contenidor, s'estava
fent una càrrega programada d'Open-Meteo. En tornar a arrencar, el servei la va tancar com a fallida ("interrupted by
a service restart") en lloc de deixar-la "en curs" per sempre.

## 6.3 Escenari B: les fonts externes no responen

Aquí la ingestió funciona, però totes les crides a internet fallen. Per provar-ho, la tornem a arrencar amb un
servidor intermediari que no existeix (`docker-compose.fail.yml`). La taula 6b i la figura 6 en mostren el resultat.

**Taula 6b.** Escenari B.

| Comprovació | Resultat |
|---|---|
| Càrrega de l'ICAEN | Acaba **`failed` en 15,7 s** |
| Reintents (log) | 4 intents per conjunt de dades, amb esperes d'uns 0,85 s, 1,1 s i 3,7 s |
| *Circuit breaker* | S'obre després del tercer conjunt; el quart falla a l'instant ("circuit open") sense esperar |
| `GET /health` | `degraded`; ICAEN `failing`, circuit `open` i l'últim error |
| Web | Banner "Mode degradat: ICAEN falla (circuit obert)"; l'historial guarda la càrrega fallida (4 errors) |
| `GET /analytics/summary` | **200** amb les dades desades |

**Figura 6.** Panell de càrregues amb la font ICAEN caiguda: circuit obert i càrrega fallida a l'historial.
*(`img/fig-06b-fallada-font.png`)*

![Figura 6](img/fig-06b-fallada-font.png)

## 6.4 Una fallada real que no havíem preparat

El 16/12/2026 la Generalitat va tancar el conjunt d'**autoconsum** (`2b4s-skfm`). Des d'aleshores respon **403 "You
must be logged in"** i al catàleg no hi ha cap conjunt que el substitueixi. Els altres tres conjunts de l'ICAEN
continuen oberts.

La plataforma va reaccionar com estava pensada. Un 403 és un error del client i **no es reintenta**. Només falla
aquell pas, la càrrega queda `partial` i les dades de parcs, plantes i del registre es desen. No s'esborra res del que ja hi
havia. Ho vam veure a l'historial (la primera càrrega parcial és del 16/12) i en provar un clon net del repositori.

El problema era una **instal·lació nova**: no tindria cap dada d'autoconsum i la saturació solar sortiria més baixa.
Per això, si aquest pas falla i la base de dades no en té cap, ara es carrega una **còpia agregada de l'última
baixada bona** (15/12/2026: 438 files, 3.073 MW) que portem al repositori, i la càrrega ho diu. El pas continua
comptant com a fallat, perquè l'error s'ha de continuar veient a `/health`. Ho cobreixen dos tests.

Aquest cas ens va ensenyar que la resiliència no és només aguantar una caiguda d'uns minuts. També cal decidir
què fem quan una font deixa d'existir.
