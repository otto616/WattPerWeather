# 4 Data model, aggregation and formulas

## 4.1 Data model

Every table has a natural key (county, day, technology, year…). This is what makes the loads safe to repeat.

**Table 3.** Main tables.

| Table | Key | Content |
|---|---|---|
| `counties` | code | name, capital, area, coordinates |
| `weather_daily` | county, date | radiation, sunshine, wind, rain, snow |
| `river_discharge_daily` | county, date | river flow |
| `energy_projects` | dataset, project, municipality | technology, MW, status |
| `capacity_aggregates` | dataset, county, technology, year | installed MW |
| `users`, `refresh_tokens`, `favorite_counties` | | accounts, sessions, followed counties and alerts |
| `etl_runs`, `request_log` | | one row per load; usage statistics |

## 4.2 Aggregation

The data arrives per day. We average it over the period asked (the last 365 days by default) and never use forecasts for the scores. For installations we add the MW in service per county and technology and divide by the county area (MW per km²), so that big and small counties can be compared.

## 4.3 Formulas

**Table 4.** How we calculate each score.

| | Solar | Wind | Hydro |
|---|---|---|---|
| **Resource** | daily radiation | wind power at 10 m: ½·ρ·mean(v³) | river flow, with a logarithm: log(1 + Q) |
| **Scaled** | from 0 to 1 between counties (min–max) | same | same |

- **Saturation** = MW per km² of the county ÷ the 90th percentile of all counties, never more than 1.
- **Opportunity = resource × (1 − saturation).** It is high only if there is a good resource **and** little built.
- **All** = the average of the three technologies.

We use a 0–1 scale because sun, wind and rivers have different units, and with a common scale we can compare them and paint them on a map. We use the 90th percentile and not the maximum because one extreme county made all the others look empty.

**Example (Garrigues, solar).** Resource = 1.00 (the most radiation). Installed power = 17.4 MW in 797 km², that is 0.022 MW/km², so saturation = 0.06. Opportunity = 1.00 × (1 − 0.06) = **0.94**, first of 43.

## 4.4 Missing data and limits

If a county has no data, the answer is `null`, never 0, because 0 would mean "bad resource". Every answer has a `data_quality` part that says what is missing or old. Our limits: hydro uses the flow of the biggest river (so the Ebro counties come first, but that is not small hydro); wind is measured at 10 m, lower than a real turbine; solar may be low for big plants built after 2023; and the scores say nothing about costs, protected land or the grid.
