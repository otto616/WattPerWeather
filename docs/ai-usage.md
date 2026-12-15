# Use of generative AI

The statement allows and encourages AI for the UI, and requires every use to be
declared with the tool and the prompts. This file is the starting point for the
"AI usage" section of the report; **complete it** with your own prompts and your
evaluation.

## Tools

| Tool | Model | Used for |
|---|---|---|
| Claude Code (VS Code extension) | Claude Opus 5.5 | First implementation of the platform from our project statement and our 10 Dec follow-up document: backend (API, ingestion service, gRPC contract), web UI, tests, Docker setup, documentation drafts |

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
