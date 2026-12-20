# 8 · Logs i interfícies

**Propietaris:** Unai (8.1 logs) i Otto (8.2 interfícies). **Extensió:** 2,5 pàgines.

## 8.1 Estratègia de logs (Unai)

- Logs **JSON** (un objecte per línia) amb marca de temps, nivell, servei i **`request_id`** que apareix a totes les
  línies d'una petició, també a la ingestió quan ve de l'API.
- **Mai** contrasenyes ni tokens (hi ha un test). Missatge d'error de login sense correu.
- **Mostra real** (quadre de codi 3): una petició seguida a l'API i a la ingestió.
- Estadístiques d'ús guardades a `request_log` i esborrades als 30 dies.

## 8.2 Interfícies (Otto)

La web té dues parts: la d'**usuari** i el **panell d'administració**. Està en català i s'adapta a mòbil.

**Web d'usuari.** Després d'entrar o de registrar-se (figura 8), l'usuari arriba a l'**atles** (figura 9). És un mapa
de Catalunya en 3D, arrossegable: cada bloc és una comarca i **l'alçada i el color són la puntuació triada**
(oportunitat, recurs o ja construït). Es pot triar la tecnologia (figura 10, vista eòlica), fer clic a una comarca i
veure'n la targeta amb la puntuació de cada tecnologia (figura 11), i obrir la **pàgina de la comarca** (figura 12) amb
el clima, les instal·lacions i el botó per seguir-la; a dalt hi ha un petit diorama amb la comarca ressaltada. També hi ha el **rànquing** (figura 16) amb gràfics que posen al mateix lloc
el recurs i la saturació, els **projectes en tràmit** i les **comarques seguides** amb alertes.

Per què un mapa així: volíem que la pregunta es pogués respondre d'un cop d'ull. Com que l'alçada és la puntuació, el
mapa és alhora el gràfic. La marca fa servir la **senyera** i un color per a cada tecnologia (ambre per al sol,
verd per al vent i blau per a l'aigua).

**Panell d'administració.** L'administrador gestiona els **usuaris** (crear, editar, canviar el rol, desactivar,
esborrar; figura 13), llança les **càrregues** i en veu el progrés en directe i l'historial (figura 14), consulta les
**dades en brut** i veu les **estadístiques d'ús** i l'estat de cada font externa (figura 15).

**Figures 8 a 16** (captures a `docs/informe/img/`): 8 entrada (`fig-08-entrada.png`), 9 atles, 10 atles en mode eòlic, 11 targeta de
comarca, 12 pàgina de comarca, 13 admin usuaris, 14 admin càrregues, 15 admin ús, 16 rànquing. *(La 15 convé tornar-la a fer després
d'un ús real, perquè el gràfic per hores es vegi ple.)*
