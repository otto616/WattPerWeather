# 9 Ús de la IA a la interfície

Hem fet servir intel·ligència artificial generativa per construir bona part de la interfície i del codi, i
l'enunciat demana declarar-ho. Aquí expliquem què vam fer servir, amb quins missatges i què vam haver de corregir.

## 9.1 Eines i models

**Taula 8. Eines i ús.**

| Eina | Model | Per a què |
|---|---|---|
| Claude Code (aplicació d'escriptori) | Claude Sonnet 5.5 | Web (atles, login, pàgines), disseny i marca, textos, proves, documentació |
| Claude Code (extensió de VS Code) | Claude Opus 5.5 | Primera implementació de la plataforma (API, ingestió, gRPC, tests i Docker) |

## 9.2 Missatges representatius

Aquests són alguns dels missatges reals (de l'Otto) que van guiar el disseny de la web:

1. *"la web ha de ser un arrossegable enorme del mapa, un mapa molt gran de Catalunya, … amb estructura,
   animacions fluides, patrons, estil de marca, colors definits, tipografia adequada."*
2. *"gira el mapa, que el sud de Catalunya quedi a l'eix y recte, com el mapa normal … que només es vegi ressaltada
   Catalunya … que el logo siguin alguna cosa relacionada amb el català, com la senyera … millora els botons …
   la web en català."*
3. *"millora el mapa el màxim que puguis, el més realista possible i dinàmic i modern."*
4. Revisió: *"revisa que tot el back està bé i que estigui tot llest per a l'entrega."*
5. Redisseny: *"reinventa la web al màxim i millora com es veu la interfície general, els gràfics i les estadístiques … fes que deixi de semblar una maqueta."*
6. El mapa 3D: *"ara vull que et centris amb el mapa, millora'l encara més, més realista, millors transicions, millors representacions del nivell de cada comarca, millor presentació del que no és Catalunya, talls més nets."*

## 9.3 Exemples de codi generat

- `web/public/js/terrain3d.js` i `terrain-data.js`: el mapa 3D sobre el relleu real: terreny, comarques pintades, columnes i
  cortines de puntuació, turbines, rius, càmera i selecció. `scene.js` és el mapa pla de reserva.
- `web/public/js/charts.js`: els gràfics propis (línia, columnes, dispersió, anells i barres), sense llibreria.
- `web/public/js/brand.js`: el logotip amb la senyera i el carregador de les nou franges.
- `backend/wpw/ingestion/http_client.py`: reintents amb espera creixent i circuit breaker.

## 9.4 Què va funcionar i què no

- **Va funcionar:** poder demanar una pantalla sencera i ajustar-la per iteracions; generar els tests amb el codi.
- **Vam haver de corregir:**
  - El primer mapa girava el territori 45° i no era el que volíem; ho vam demanar d'una altra manera (nord amunt).
  - Una protecció de secrets feia caure la ingestió; ho vam detectar en arrencar un clon net i la vam fer per servei.
  - Les pàgines `/docs` de l'API carregaven fitxers d'un CDN i es veien en blanc amb la VPN; ara van dins l'API.
  - Alguns textos de l'API sortien en anglès a la web en català; vam afegir una traducció a la interfície.
- **Què hem verificat nosaltres:** hem provat la web al navegador en pantalla d'ordinador i de mòbil, hem passat els
  77 tests, hem arrencat un clon net i hem llegit el codi de les parts que hem de defensar. Jo (Otto) he provat la web al navegador, en clar i en fosc i en pantalla d'ordinador i de mòbil; he comprovat que el mapa 3D es veu amb WebGL i que, sense WebGL, la web mostra el mapa pla de reserva; he contrastat les xifres de l'informe amb les respostes reals de l'API i amb els fitxers de Locust, i he tornat a fer les captures de les figures quan el disseny va canviar.

## 9.5 Avaluació crítica

La IA accelera molt la feina, però **no sap per si sola què volem**: cal explicar-li el context, revisar el resultat i
provar-lo de veritat (al navegador, amb dades reals). Les errades més greus no van ser de sintaxi sinó de
suposicions (per exemple, les unitats de les dades o el secret que no existia en un servei). Per això tots dos hem de
saber explicar el codi i no donar res per bo només perquè "funciona".
