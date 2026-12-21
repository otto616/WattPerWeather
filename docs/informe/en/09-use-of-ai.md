# 9 Use of AI in the interface

We used generative artificial intelligence to build a large part of the interface and of the code, and the statement asks us to declare it. Here we explain what we used, with which prompts and what we had to correct.

## 9.1 Tools and models

**Table 8.** Tools and use.

| Tool | Model | What for |
|---|---|---|
| Claude Code (desktop application) | Claude Sonnet 5.5 | Web (atlas, login, pages), design and brand, texts, tests, documentation |
| Claude Code (VS Code extension) | Claude Opus 5.5 | First implementation of the platform (API, ingestion, gRPC, tests and Docker) |

## 9.2 Representative prompts

These are some of the real prompts (from Otto) that guided the design of the web. They were written in Catalan; we give a translation.

1. *"The web must be a huge draggable map, a very large map of Catalonia, … with structure, smooth animations, patterns, brand style, defined colours, suitable typography."*
2. *"Rotate the map so that the south of Catalonia is on the straight Y axis, like a normal map … only Catalonia highlighted … make the logo something related to Catalan culture, like the senyera … improve the buttons … the web in Catalan."*
3. *"Improve the map as much as you can, as realistic as possible and dynamic and modern."*
4. Review: *"Check that the whole back end is fine and that everything is ready for delivery."*
5. Redesign: *"Reinvent the web as much as possible and improve how the general interface, the charts and the statistics look … make it stop looking like a mock-up."*
6. The 3D map: *"Now I want you to focus on the map, improve it even more, more realistic, better transitions, better representations of the level of each county, a better presentation of what is not Catalonia, cleaner cuts."*

## 9.3 Examples of generated code

- `web/public/js/terrain3d.js` and `terrain-data.js`: the 3D map on the real relief: terrain, painted counties, score columns and curtains, turbines, rivers, camera and selection. `scene.js` is the flat fallback map.
- `web/public/js/charts.js`: our own charts (line, columns, scatter, rings and bars), with no library.
- `web/public/js/brand.js`: the logo with the senyera and the loader of the nine stripes.
- `backend/wpw/ingestion/http_client.py`: retries with growing waits and a circuit breaker.

## 9.4 What worked and what did not

- **What worked:** being able to ask for a whole screen and adjust it by iterations; generating the tests together with the code.
- **What we had to correct:**
  - The first map rotated the territory by 45° and it was not what we wanted; we asked again in another way (north up).
  - A secret-protection check made the ingestion service crash; we detected it when starting a clean clone and made it per service.
  - The API's `/docs` pages loaded files from a CDN and appeared blank over the VPN; they are now served by the API.
  - Some API texts appeared in English in the Catalan web; we added a translation in the interface.
- **What we verified ourselves:** we tested the web in the browser on a desktop and on a mobile screen, ran the 77 tests, started a clean clone and read the code of the parts we have to defend. I (Otto) tested the web in the browser, in light and dark themes and on desktop and mobile screens; I checked that the 3D map renders with WebGL and that, without WebGL, the web shows the flat fallback map; I compared the figures of the report with the real API responses and with Locust's files, and I retook the screenshots of the figures when the design changed.

## 9.5 Critical assessment

AI speeds up the work a lot, but it **does not know by itself what we want**: it needs the context explained, the result reviewed and a real test (in the browser, with real data). The most serious mistakes were not of syntax but of assumptions (for example, the units of the data or the secret that did not exist in one service). That is why both of us have to be able to explain the code and not take anything for granted just because it "works".
