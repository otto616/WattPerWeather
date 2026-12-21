# 4 Data model, aggregation and formulas

## 4.1 Data model

Everything we store has a natural key (county, day, technology, year…) that is the primary or unique key. This is what makes loads **idempotent**. Figure 3 shows the main tables.

**Figure 3.** Data model.

```
counties (code, name, capital, area_km2, lat, lon)
   ├──< weather_daily         (county, date)  radiation, sunshine, mean and max wind, rain, snow
   ├──< river_discharge_daily (county, date)  maximum and mean flow of the sampling points
   ├──< energy_projects       (dataset, project, municipality)  technology, MW, state
   ├──< capacity_aggregates   (dataset, county, technology, year)  MW and number of installations
   └──< favorite_counties     (user, county)  note and alert
users ──< refresh_tokens        etl_runs (one row per load)        request_log (usage statistics)
```

## 4.2 Aggregation

Data arrive per day and we aggregate them according to the request: day, week or month for the series of a county, and the **mean of the period** (the last 365 days by default) for the scores. Forecasts are never used for scoring. For installations we add the **MW in service per county and technology** and divide them by the area of the county to get the density (MW per km²), so that a large and a small county can be compared.

## 4.3 Formulas

**Table 3.** How each score is computed.

| Step | Solar | Wind | Hydro |
|---|---|---|---|
| **Resource** (mean of the period) | Daily radiation (MJ/m²) | Wind power at 10 m: ½·ρ·mean(v³), ρ = 1.225 kg/m³ | Flow of the main river (m³/s), with a logarithm: log(1 + Q) |
| **Resource from 0 to 1** | Min–max normalisation among counties | Same | Same |
| **Installed MW** | Self-consumption + solar plants in service | Wind farms in service | Register of production plants (last year, 2023) |

Then, for every technology:

- **Saturation** = density of the county ÷ 90th percentile of the densities of the counties that have capacity, capped at 1.
- **Opportunity = resource × (1 − saturation).** It is only high if there is a good resource **and** little built.
- **All** is the mean of the three technologies.

**Why from 0 to 1.** Sun, wind and rivers are measured in different units. With a common scale they can be compared, multiplied and painted on a map. It serves to **compare counties with each other**, not as an absolute measure of production. We use the **90th percentile** and not the maximum because with the maximum a single extreme county made all the others look empty.

**Table 4.** Example with real data (Garrigues, solar, 15/12/2026).

| Step | Value |
|---|---|
| Normalised resource (radiation) | 1.00 (the county with the most radiation) |
| Installed solar power | 17.4 MW in 797 km², that is 0.022 MW/km² |
| Saturation (0.022 ÷ 90th percentile, about 0.39 MW/km²) | 0.06 |
| **Opportunity** = 1.00 × (1 − 0.06) | **0.94**, first of 43 |

## 4.4 Missing data

Every analytical response carries a `data_quality` block that says whether the data are complete, which sources are late and which counties have no data. A county without data appears as **`null`, never as 0**, because a 0 would mean "bad resource", which is not the same as "we do not know".

## 4.5 Limitations

We state them openly:

- **Hydro:** the resource is the absolute flow of the main river. That is why Montsià and Terra Alta come first, because of the Ebro, which is not small hydro.
- **Wind:** we use the measurement at 10 m, which underestimates the wind at turbine height; it only serves to compare.
- **Solar:** large plants built after 2023 may be missing, and the figure may be a bit low.
- Scores are **relative to Catalonia**: they take no account of costs, protected land or grid connection.
