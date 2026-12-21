# 9 Use of AI in the interface

We used generative AI to build a big part of the interface and the code, and we declare it here.

## 9.1 Tools

**Table 8.** Tools used.

| Tool | Model | Used for |
|---|---|---|
| Claude Code (desktop app) | Claude Sonnet 5.5 | web (atlas, pages), design, texts, tests, documentation |
| Claude Code (VS Code) | Claude Opus 5.5 | first version of the platform (API, ingestion, gRPC, tests, Docker) |

## 9.2 Some of our prompts

They were written in Catalan; this is a translation.

1. *"The web must be a huge draggable map of Catalonia … with smooth animations, brand style, defined colours and good typography."*
2. *"Rotate the map so that north is up, only Catalonia highlighted, a logo related to the senyera, better buttons, and the web in Catalan."*
3. *"Check that the whole back end is fine and ready for delivery."*
4. *"Reinvent the web and improve the interface, the charts and the statistics … make it stop looking like a mock-up."*
5. *"Focus on the map: more realistic, better transitions, better way to show the level of each county, clearer cuts."*

Examples of generated code: `web/public/js/terrain3d.js` (the 3D map), `web/public/js/charts.js` (our charts) and `backend/wpw/ingestion/http_client.py` (retries and circuit breaker).

## 9.3 What worked and what we had to fix

- **It worked well** for building a whole screen and improving it in steps, and for writing tests together with the code.
- **We had to fix:** the first map rotated Catalonia 45° and it was not what we wanted; a secret check made the ingestion crash (we found it when starting a clean clone); the `/docs` page loaded files from a CDN and was blank over the VPN, so now the API serves them; and some API messages appeared in English in the Catalan web.
- **What we checked ourselves:** we ran the 77 tests, started a clean clone, and read the code we have to defend. Otto also tested the web in the browser in light and dark themes on desktop and mobile, checked that the 3D map works and that it falls back to a flat map without WebGL, compared the numbers in this report with the real API answers and Locust files, and retook the screenshots when the design changed.

## 9.4 Our opinion

AI saves a lot of time, but it does not know what we want. We have to explain the context, review the result and test it for real. The worst mistakes were wrong assumptions (data units, a secret that did not exist), not syntax. That is why we both need to be able to explain the code.
