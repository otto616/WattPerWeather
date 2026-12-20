# 3 · APIs públiques i pipeline d'ingestió

**Propietari:** Otto. **Extensió:** 2 pàgines. **Base:** [../analytics.md](../analytics.md), `backend/wpw/ingestion/`.

## Què ha de dir

1. **Les dues fonts**, per què les vam triar i què en prenem (taula 2):
   - **Open-Meteo**: arxiu històric (ERA5), previsió i cabal de rius (GloFAS). Sense clau.
   - **ICAEN (portal de dades obertes de la Generalitat)**: parcs eòlics `dh5g-4nit`, plantes solars `ggx8-jkp4`,
     autoconsum `2b4s-skfm` i registre de producció `arbg-m6sq` (acaba el 2023).
2. **Límits i condicions d'ús** (l'enunciat ho demana!). Open-Meteo: 600 crides per minut, 5.000 per hora i
   10.000 per dia, ús no comercial, atribució (CC BY 4.0). ICAEN: reutilització citant la font (**comprovar
   la llicència exacta** i posar-la aquí). Com això justifica la freqüència: **6 h** per al temps i **24 h** per a les centrals.
3. **REData descartada**: explicar la prova i per què.
4. **El pipeline** (figura 2): planificador → ETL (descarrega, neteja, desa) → base de dades; càrrega incremental;
   **idempotència** (`INSERT … ON CONFLICT`); pauses per respectar límits; registre de cada càrrega a `etl_runs`
   (inici, final, llegits, desats, errors); càrrega manual `POST /etl/{font}/run`.
5. **Neteja de dades reals** (és la part més "nostra"): parcs eòlics sense número d'expedient, potències d'autoconsum en W
   en comptes de kW, el Lluçanès com a comarca 43.
6. **(Si es fa O1)** una frase sobre el relleu: s'ha construït un cop amb Open-Meteo Elevation (Copernicus DEM) i el
   sistema en marxa no en depèn.

## Figures i taules suggerides

- Taula 2: fonts, què en prenem, límits, llicència i freqüència.
- Figura 2: pipeline d'ingestió.
