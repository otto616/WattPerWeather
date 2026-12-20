# Use of generative AI

The statement allows and encourages AI for the UI, and requires every use to be
declared with the tool and the prompts. This file is the starting point for the
"AI usage" section of the report; **complete it** with your own prompts and your
evaluation.

## Tools

| Tool | Model | Used for |
|---|---|---|
| Claude Code (VS Code extension) | Claude Opus 5.5 | First implementation of the platform from our project statement and our 10 Dec follow-up document: backend (API, ingestion service, gRPC contract), web UI, tests, Docker setup, documentation drafts |

## Part de l'Unai: backend, qualitat, resiliència, prova de càrrega i informe

*(Cada persona omple només la seva part.)*

**Eina:** Claude Code (extensió de VS Code), model Claude Opus 5.5, en una sola conversació llarga del 14 al
20/12/2026.

**Per a què:**
- La primera versió de tota la plataforma (14–15/12): API, servei d'ingestió gRPC, ETL, web, tests, Docker i proves de
  càrrega.
- Explicacions per preparar el seguiment (16/12): els endpoints i l'estructura del codi.
- Les tasques U1–U9 del pla de treball (20/12):
  - clon net;
  - tests amb PostgreSQL, d'integració gRPC i prova de fum;
  - purga de tokens i revisió de robustesa;
  - assaig dels escenaris de fallada;
  - prova de càrrega final, mostres de logs;
  - les meves seccions de l'informe i les figures 1, 4, 7 i 17.

**Missatges representatius (de l'Unai, literals):**

1. "Hola, necesito que me ayudes con una práctica ahora tepaso el repo donde esta todo y lo implementas", amb el
   repositori i el nostre document de seguiment del 10/12.
2. "Que tenemos de saber para la followup de hoy" · "explicame los endpoints" · "como funciona la estructura del
   codigo en general".
3. "Hola, creo que mi compañero a añadido nuevas cosas a hacer, lo revisas" i, després del resum del pla, "si hazlo todo".

**Què va trobar el procés i no el vam acceptar a cegues:**

- El **clon net** va destapar que el conjunt d'autoconsum de la Generalitat responia 403 des del 16/12. Abans d'escriure
  res ho vam comprovar fora de Docker, amb la metadada i el catàleg del portal. La solució (còpia agregada de l'última
  baixada bona) té dos tests i està explicada a la secció 6.4.
- Un test d'integració gRPC fallava de tant en tant. No era un error del codi: SQLite en memòria comparteix una sola
  connexió entre fils i a vegades es perd una escriptura. Ho vam veure repetint el test 8 vegades abans i després del canvi, i
  contra PostgreSQL real.
- La prova de càrrega final va donar una línia base millor que la del 15/12 (31 ms contra 140 ms de p95). No la vam
  amagar: la vam repetir per confirmar-la i expliquem a l'informe les dues xifres i el que va canviar.
- Les xifres de l'informe (latències, temps de recuperació, files, MW) surten de proves executades el mateix dia,
  no de valors estimats.

*(Unai: revisa aquest text i afegeix-hi, amb les teves paraules, què has comprovat tu a mà i què has canviat
directament.)*

## Prompts

1. "Hola, necesito que me ayudes con una práctica … lo implementas" + the repository
   (statement, reporting guidelines, good-practice document) and our follow-up
   document "WattPerWeather – Project Overview (10 Dec 2026)".
2. Decisions the assistant asked us to confirm: API pair (Open-Meteo + ICAEN),
   optional module (E, gRPC), delivery (commits + push on a branch).

(Add the later prompts you use to change or extend the code.)

## Examples of generated code

* `web/public/js/views/user.js` – the Leaflet choropleth coloured by opportunity and
  the overlay chart (potential bars + saturation line, one 0–1 axis).
* `backend/wpw/ingestion/http_client.py` – retries with exponential backoff and the circuit breaker.

## What worked and what did not (to be completed by the team)

* Worked: … (e.g. consistent error format, tests generated together with the code).
* Did not work / had to be corrected: the first ICAEN ETL dropped every wind farm
  in service (they have no application number) and over-counted self-consumption
  (mixed W/kW units); both were found by checking the real data and fixed.
* What we verified by hand: …
