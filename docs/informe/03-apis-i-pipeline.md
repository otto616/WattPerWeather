# 3 APIs públiques i pipeline d'ingestió

## 3.1 Les dues fonts i per què les vam triar

Volíem dues fonts diferents que es poguessin creuar **per comarca**. Vam triar **Open-Meteo** per al clima i
**el portal de dades obertes de la Generalitat (ICAEN)** per a les instal·lacions energètiques. La taula 2 resumeix
què en prenem, els límits i les condicions d'ús.

**Taula 2. Fonts de dades, límits i freqüència de càrrega.**

| | Open-Meteo | ICAEN (Generalitat) |
|---|---|---|
| Què en prenem | Radiació solar, sol, vent a 10 m, pluja i neu per dia; cabal de rius per dia | Parcs eòlics, plantes solars, autoconsum i registre de centrals |
| Serveis | Arxiu històric (ERA5), previsió i cabal de rius (GloFAS) | Portal Socrata (SODA 2.1), conjunts `dh5g-4nit`, `ggx8-jkp4`, `2b4s-skfm`, `arbg-m6sq` |
| Clau o registre | No | No (amb un token opcional els límits pugen) |
| Límits | 600 crides per minut, 5.000 per hora i 10.000 per dia; cada ubicació demanada compta | Es limita per IP sense token |
| Condicions d'ús | Gratis, ús no comercial, cal citar (CC BY 4.0) | Llicència de dades obertes de la Generalitat: es pot reutilitzar citant l'ICAEN |
| Freqüència | **Cada 6 hores** (el clima canvia sovint) | **Cada 24 hores** (les instal·lacions canvien poc) |

Els límits i les condicions les vam comprovar abans d'escollir les fonts, perquè justifiquen la freqüència: amb
10.000 crides al dia no té sentit tornar-ho a baixar tot cada minut, i les instal·lacions no canvien cada hora.
Les fronteres de les 43 comarques les vam baixar un sol cop del mateix portal de la Generalitat (conjunt
`aasi-gwnd`) i les tenim al repositori com a dades de referència: no es consulten mentre el sistema funciona.

**Per què no REData.** El primer pla era fer servir REData (Red Eléctrica) com a segona font. Després de provar-la
vam veure que només dona dades de **Catalunya sencera o d'Espanya**, mai d'una comarca, i que les dades recents de
Catalunya hi faltaven. Per això la vam canviar per l'ICAEN, que sí té cada projecte amb el seu municipi.

## 3.2 El pipeline

Un servei d'ingestió separat executa una **ETL** (extreure, transformar, carregar) per a cada font. La figura 2
mostra el recorregut.

**Figura 2.** Pipeline d'ingestió: *Planificador (6 h / 24 h) o càrrega manual → ETL (descarregar, netejar) → base
de dades → `etl_runs` (registre)*. *(Dibuixar com a diagrama a `img/fig-02-pipeline.png`.)*

Què fa cada ETL:

- **Descarrega i normalitza.** Open-Meteo: per a cada comarca fem servir un punt representatiu per al clima i entre 2 i
  6 punts per al cabal dels rius (ens quedem amb el cabal més gran de cada dia, com a aproximació del riu principal).
  ICAEN: demanem les dades ja **agregades al servidor** amb SoQL, de manera que d'unes 143.000 files d'autoconsum
  només en baixem unes 2.000.
- **Respecta els límits.** Fem pauses entre peticions segons el cost de cada una (pressupost de 450 per minut,
  per sota del límit de 600) i agrupem les comarques en lots.
- **És incremental.** Open-Meteo només demana des de l'últim dia desat menys 3 dies de solapament; la primera vegada
  baixa 730 dies d'historial.
- **És idempotent.** Desa amb `INSERT … ON CONFLICT`: si la mateixa càrrega s'executa dos cops, **no es creen
  duplicats**. A més, una càrrega manual porta una clau (`Idempotency-Key`) i repetir-la torna la mateixa càrrega.
- **Es registra.** Cada càrrega queda a la taula `etl_runs` amb l'inici, el final, els registres llegits i desats i
  els errors. A la primera càrrega d'Open-Meteo vam llegir 215.539 valors i en vam desar 63.511; a la d'ICAEN, 3.582
  i 2.123.
- **Va en segon pla.** Es planifica (cada 6 i 24 hores) i també es pot llançar a mà amb `POST /etl/{font}/run`
  (només administradors), sense bloquejar l'API.

## 3.3 Neteja de dades reals

Les dades reals no són netes, i el més útil del projecte ha estat descobrir-ho:

- Els **parcs eòlics en servei no tenen número d'expedient** i al principi els perdíem; ara fem servir el nom com a
  identificador.
- Un projecte que passa per diversos municipis apareix repetit i, segons l'estat, la potència total surt a totes les
  files o només a la primera. Ens quedem amb el màxim com a total i el repartim entre municipis.
- El registre d'**autoconsum barrejava W i kW**: hi havia 14.000 "habitatges" de 100 a 1.000 kW. Qualsevol potència per
  sobre del màxim plausible (100 kW per a habitatges, 1 MW per a la resta) es tracta com un error d'unitats i
  s'imputa amb la mitjana plausible de l'ús.
- **Hi ha 43 comarques**, no 42: l'ETL va fallar amb el Lluçanès, creat el 2023, i vam afegir-lo.

## 3.4 Relleu del terreny

El mapa 3D de la web es dibuixa sobre el **relleu real** de Catalunya i del seu entorn. Les alçades vénen de les *Terrain
Tiles* d'AWS Open Data (imatges d'elevació que combinen SRTM, NASADEM, EU-DEM i ETOPO1, també amb el fons del mar). Un script
(`scripts/build_terrain.py`) en va baixar **un sol cop** 81 tessel·les (uns 10 MB), les va passar a una quadrícula de 1024 × 1004
punts (un punt cada uns 460 m) i va desar el resultat al repositori (`web/public/data/terrain.bin`, 2 MB). La web en calcula
l'ombra del relleu i el terreny en 3D amb la llibreria three.js, que servim nosaltres mateixos. Així **el sistema en marxa no
depèn de cap API de relleu** i el mapa funciona sense internet. És una tercera font de dades, però estàtica: només es fa servir
per construir el mapa. Si el navegador no té WebGL, la web mostra un mapa pla de reserva.
