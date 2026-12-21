# 3 Public APIs and ingestion pipeline

## 3.1 The two sources and why we chose them

We wanted two different sources that could be crossed **by county**. We chose **Open-Meteo** for the climate (Open-Meteo, n.d.) and **the Generalitat's open data portal (ICAEN)** for the energy installations (Generalitat de Catalunya, n.d.). Table 2 summarises what we take from each one, their limits and their terms of use.

**Table 2.** Data sources, limits and load frequency.

| | Open-Meteo | ICAEN (Generalitat) |
|---|---|---|
| What we take | Solar radiation, sunshine, wind at 10 m, rain and snow per day; river flow per day | Wind farms, solar plants, self-consumption and the register of production plants |
| Services | Historical archive (ERA5), forecast and river flow (GloFAS) | Socrata portal (SODA 2.1), datasets `dh5g-4nit`, `ggx8-jkp4`, `2b4s-skfm`, `arbg-m6sq` |
| Key or registration | No | No (an optional token raises the limits) |
| Limits | 600 calls per minute, 5,000 per hour and 10,000 per day; every requested location counts | Limited by IP without a token |
| Terms of use | Free, non-commercial use, attribution required (CC BY 4.0) | Open data licence of the Generalitat: reuse allowed citing ICAEN |
| Frequency | **Every 6 hours** (the weather changes often) | **Every 24 hours** (installations change slowly) |

We checked the limits and terms before choosing the sources, because they justify the frequency: with 10,000 calls a day it makes no sense to download everything again every minute, and installations do not change every hour. The boundaries of the 43 counties were downloaded once from the same Generalitat portal (dataset `aasi-gwnd`) and are in the repository as reference data: they are not queried while the system runs.

**Why not REData.** The first plan was to use REData (Red Eléctrica) as the second source. After trying it we saw that it only gives data for **the whole of Catalonia or Spain**, never for a county, and that the recent data for Catalonia was missing. So we replaced it with ICAEN, which does have every project with its municipality.

## 3.2 The pipeline

A separate ingestion service runs an **ETL** (extract, transform, load) for each source. Figure 2 shows the route.

**Figure 2.** Ingestion pipeline: *scheduler (6 h / 24 h) or manual load → ETL (download, clean) → database → `etl_runs` (log)*.

![Figure 2](../img/fig-02-pipeline.png)

What each ETL does:

- **It downloads and normalises.** Open-Meteo: for each county we use one representative point for the weather and between 2 and 6 points for the river flow (we keep the largest flow of each day, as an approximation of the main river). ICAEN: we ask for the data already **aggregated on the server** with SoQL, so of about 143,000 self-consumption rows we only download about 2,000.
- **It respects the limits.** We pause between requests according to the cost of each one (a budget of 450 per minute, below the limit of 600) and group counties in batches.
- **It is incremental.** Open-Meteo only asks from the last stored day minus 3 days of overlap; the first time it downloads 730 days of history.
- **It is idempotent.** It stores with `INSERT … ON CONFLICT`: if the same load runs twice, **no duplicates are created**. Besides, a manual load carries a key (`Idempotency-Key`) and repeating it returns the same load.
- **It is logged.** Every load is recorded in the `etl_runs` table with its start, end, records read and stored, and errors. In the first Open-Meteo load we read 215,539 values and stored 63,511; in the ICAEN one, 3,582 and 2,123.
- **It runs in the background.** It is scheduled (every 6 and 24 hours) and can also be started by hand with `POST /etl/{source}/run` (administrators only), without blocking the API.

## 3.3 Cleaning real data

Real data is not clean, and discovering it has been the most useful part of the project:

- **Wind farms in service have no file number** and at first we lost them; now we use the name as identifier.
- A project that spans several municipalities appears repeated and, depending on its state, the total power appears on every row or only on the first. We keep the maximum as the total and split it among the municipalities.
- The **self-consumption register mixed W and kW**: there were 14,000 "homes" of 100 to 1,000 kW. Any power above the plausible maximum (100 kW for homes, 1 MW for the rest) is treated as a unit error and imputed with the plausible mean of that use.
- **There are 43 counties**, not 42: the ETL failed with Lluçanès, created in 2023, and we added it.

## 3.4 Terrain relief

The 3D map of the web is drawn on the **real relief** of Catalonia and its surroundings. The heights come from the *Terrain Tiles* of AWS Open Data (Amazon Web Services, n.d.), elevation images that combine SRTM, NASADEM, EU-DEM and ETOPO1, also with the sea floor. A script (`scripts/build_terrain.py`) downloaded **once** 81 tiles (about 10 MB), converted them into a grid of 1024 × 1004 points (one point every 460 m or so) and stored the result in the repository (`web/public/data/terrain.bin`, 2 MB). The web computes the shading and the 3D terrain with the three.js library (three.js, n.d.), which we serve ourselves. This way **the running system does not depend on any relief API** and the map works without internet access. It is a third data source, but a static one: it is only used to build the map. If the browser has no WebGL, the web shows a flat fallback map.
