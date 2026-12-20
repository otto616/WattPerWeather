# 4 Model de dades, agregació i fórmules

## 4.1 Model de dades

Tot el que desem té una clau natural (comarca, dia, tecnologia, any…) que és clau primària o única. Això és el que
fa possible que les càrregues siguin **idempotents**. La figura 3 mostra les taules principals.

**Figura 3.** Model de dades.

```
counties (code, name, capital, area_km2, lat, lon)
   ├──< weather_daily        (county, date)  radiació, sol, vent mitjà i màxim, pluja, neu
   ├──< river_discharge_daily (county, date)  cabal màxim i mitjà dels punts de mostreig
   ├──< energy_projects      (dataset, project, municipi)  tecnologia, MW, estat
   ├──< capacity_aggregates  (dataset, county, tecnologia, any)  MW i nombre d'instal·lacions
   └──< favorite_counties    (user, county)  nota i alerta
users ──< refresh_tokens        etl_runs (una fila per càrrega)        request_log (estadístiques d'ús)
```

*(Dibuixar net a `img/fig-03-model-dades.png`.)*

## 4.2 Agregació

Les dades arriben per dia i les agreguem segons el que es demana: dia, setmana o mes per a les sèries d'una comarca, i
la **mitjana del període** (per defecte els últims 365 dies) per a les puntuacions. Les previsions mai s'usen per
puntuar. De les instal·lacions sumem els **MW en servei per comarca i tecnologia** i els dividim per l'àrea de la
comarca per obtenir la densitat (MW per km²), de manera que una comarca gran i una de petita es puguin comparar.

## 4.3 Fórmules

**Taula 3. Com calculem cada puntuació.**

| Pas | Solar | Eòlica | Hidro |
|---|---|---|---|
| **Recurs** (mitjana del període) | Radiació diària (MJ/m²) | Potència del vent a 10 m: ½·ρ·mitjana(v³), ρ = 1,225 kg/m³ | Cabal del riu principal (m³/s), amb logaritme: log(1 + Q) |
| **Recurs de 0 a 1** | Normalització mínim–màxim entre les comarques | Igual | Igual |
| **MW instal·lats** | Autoconsum + plantes solars en servei | Parcs eòlics en servei | Registre de producció (últim any, 2023) |

Després, per a cada tecnologia:

- **Saturació** = densitat de la comarca ÷ percentil 90 de les densitats de les comarques que tenen potència,
  tallat a 1.
- **Oportunitat = recurs × (1 − saturació).** Només és alta si hi ha bon recurs **i** poc construït.
- **Totes** és la mitjana de les tres tecnologies.

**Per què de 0 a 1.** El sol, el vent i els rius es mesuren amb unitats diferents. Amb una escala comuna es poden
comparar, multiplicar i pintar en un mapa. Serveix per **comparar comarques entre elles**, no com a mesura absoluta de
producció. Fem servir el **percentil 90** i no el màxim perquè amb el màxim una sola comarca extrema feia semblar que
totes les altres estaven buides.

**Taula 4. Exemple amb dades reals (Garrigues, solar, 15/12/2026).**

| Pas | Valor |
|---|---|
| Recurs (radiació) normalitzat | 1,00 (és la comarca amb més radiació) |
| Potència solar instal·lada | 17,4 MW en 797 km², és a dir 0,022 MW/km² |
| Saturació (0,022 ÷ percentil 90, unes 0,39 MW/km²) | 0,06 |
| **Oportunitat** = 1,00 × (1 − 0,06) | **0,94**, primera de 43 |

## 4.4 Dades que falten

Cada resposta analítica porta un bloc `data_quality` que diu si les dades són completes, quines fonts tenen retard i
quines comarques no tenen dades. Una comarca sense dades surt amb **`null`, mai amb un 0**, perquè un 0 voldria dir
"mal recurs" i no és el mateix que "no ho sabem".

## 4.5 Limitacions

Les reconeixem obertament:

- **Hidro:** el recurs és el cabal absolut del riu principal. Per això Montsià i Terra Alta surten primeres pel pas de
  l'Ebre, que no és minihidràulica.
- **Vent:** usem la mesura a 10 m, que subestima el vent a l'alçada d'un aerogenerador; només serveix per comparar.
- **Solar:** les plantes grans posteriors al 2023 poden faltar, i la xifra pot sortir una mica baixa.
- Les puntuacions són **relatives a Catalunya**: no tenen en compte costos, terreny protegit ni connexió a la xarxa.
