# 4 · Model de dades, agregació i fórmules

**Propietari:** Otto. **Extensió:** 2 pàgines. **Base:** [../analytics.md](../analytics.md), `backend/wpw/core/models.py`.

## Què ha de dir

1. **Model de dades** (figura 3): `counties`, `weather_daily`, `river_discharge_daily`, `energy_projects`,
   `capacity_aggregates`, `users`, `refresh_tokens`, `favorite_counties`, `etl_runs`, `request_log`. Claus primàries i
   per què això fa les ETL idempotents.
2. **Agregació**: dia → mes → període; sumes de MW per comarca i tecnologia; densitat per km².
3. **Fórmules** (taula 3), amb un **exemple numèric** que es pugui seguir:
   - **Recurs** (0–1, min–max entre comarques): solar = radiació mitjana; eòlica = ½·ρ·mitjana(v³) a 10 m;
     hidro = log(1 + cabal del riu principal).
   - **Saturació** = MW per km² dividit pel **percentil 90** de les comarques amb potència, tallat a 1.
   - **Oportunitat** = recurs × (1 − saturació). "Totes" és la mitjana de les tres.
4. **Per què de 0 a 1** i per què el percentil 90 i no el màxim (una comarca extrema feia semblar buides totes les altres).
5. **Dades que falten**: com es marca (`data_quality`) i que una comarca sense dades surt amb `null`, mai 0.
6. **Limitacions** (sincerament): hidro (l'Ebre), vent a 10 m, solar posterior al 2023, puntuacions relatives.

## Figures i taules suggerides

- Figura 3: esquema de la base de dades.
- Taula 3: fórmules.
- Taula 4: exemple de càlcul per a una comarca (valors reals).
