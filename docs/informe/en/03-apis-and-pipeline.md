# 3 Public APIs and ingestion pipeline

## 3.1 The two APIs and why we chose them

We needed two sources that could be joined **by county**. We chose **Open-Meteo** for the weather (Open-Meteo, n.d.) and the **open data portal of the Generalitat (ICAEN)** for the installations (Generalitat de Catalunya, n.d.).

**Table 2.** The sources, their limits and how often we load them.

| | Open-Meteo | ICAEN |
|---|---|---|
| What we take | Radiation, wind, rain, snow and river flow per day | Wind farms, solar plants, self-consumption, production register |
| Key needed | No | No |
| Limits | 600 calls per minute, 5,000 per hour, 10,000 per day | Limited by IP without a token |
| Terms | Free for non-commercial use, give credit (CC BY 4.0) | Open data, reuse allowed if we cite ICAEN |
| We load it | **Every 6 hours** | **Every 24 hours** |

We checked the limits first because they decide how often we can load. With 10,000 calls a day we cannot download everything every minute, and installations do not change every hour. The county borders were downloaded once from the same portal and are stored in the repository.

**Why not REData.** We wanted to use REData (Red Eléctrica), but it only gives data for the whole of Catalonia or Spain, never for one county. So we changed to ICAEN.

## 3.2 The pipeline

The ingestion service runs one ETL (extract, transform, load) for each source:

1. **Download.** Open-Meteo gives us weather and river flow for each county. For ICAEN we ask the server to add up the data first (SoQL), so we download about 2,000 rows instead of 143,000.
2. **Respect the limits.** We wait between requests and send counties in batches.
3. **Only what is new.** Open-Meteo is incremental: we ask from the last stored day (with 3 days of overlap). The first time it downloads 730 days.
4. **Safe to repeat.** We save with `INSERT … ON CONFLICT`, so running the same load twice does not create duplicates. A manual load also has an `Idempotency-Key`.
5. **Logged.** Each load is saved in the table `etl_runs` (start, end, rows read, rows saved, errors).

A load can be started by the scheduler or by an admin with `POST /etl/{source}/run`.

## 3.3 Dirty real data

Real data is not clean. These were the problems we found:

- Wind farms in service have no file number, so we use the name as ID.
- The self-consumption data mixed W and kW (14,000 "homes" of 100 to 1,000 kW). Values above a realistic maximum are treated as unit errors and replaced with the average.
- There are **43 counties**, not 42: our ETL failed with Lluçanès, a county created in 2023.

## 3.4 Relief for the 3D map

The 3D map uses real terrain heights from the *Terrain Tiles* of AWS Open Data (Amazon Web Services, n.d.). A script downloaded them once and saved a 2 MB file in the repository. The web draws it with three.js (three.js, n.d.). So the running system does not call any relief API, and if the browser has no WebGL it shows a flat map instead.
