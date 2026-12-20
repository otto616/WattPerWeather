# Web design system (interface in Catalan)

**Idea.** Catalonia is raised, like a relief model, on top of a table-top diorama of the Iberian peninsula, seen from the south with north straight up (only a tilt, no rotation). Every county is a tile whose
**height and colour are the score** (opportunity, resource or "already built"), so the map is also the chart.
The logo is a senyera (nine stripes, five gold and four red) lying like a table with a wind turbine planted on it; the same nine stripes are the loader and the band on the login card.

| Token | Value | Use |
|---|---|---|
| Ink | `#14232c` | text, active controls, the base of every surface |
| Fog / Paper | `#edf1f1` / `#fafbfa` | page and panels |
| Gold / red (senyera) | `#fcdd09` / `#da121a` | brand: logo, primary buttons (gold with a red foot), loader |
| Sol (solar) | `#f2a619` | solar data |
| Vent (wind) | `#12a38a` | wind, positive states |
| Aigua (hydro) | `#2d7dd2` | hydro, links |

Sequential colour ramps per technology live in `web/public/js/iso.js` (`RAMPS`).

**Type.** Bricolage Grotesque for headings and numbers, Instrument Sans for the interface
(`web/public/css/app.css`, font files expected in `web/public/fonts/`; system fonts are the fallback).

**Patterns** (SVG, in `scene.js`): solar cells on solar tiles, wind streaks, water ripples, dots for "all three",
iso hatch for neighbouring land, diagonal hatch for "no data", animated wave dashes on the sea.

**Motion.** One orchestrated moment: tiles rise from the north-west to the south-east when the atlas opens
(950 ms, exponential ease-out) and morph when the technology changes. Everything else answers an action:
hover lifts a tile, a click flies the camera to the county, buttons scale to 0.97 on press. Ambient motion
(turbines, waves, clouds with a parallax factor of 1.22) stops with `prefers-reduced-motion`.

**Map controls.** Drag with inertia, wheel or pinch to zoom around the cursor, arrow keys pan, `+`/`-` zoom,
`0` shows all of Catalonia, `Esc` closes the county card; the minimap drags the camera too.

**Files.** `iso.js` (projection, extrusion, colours), `scene.js` (SVG world and camera), `views/map.js`
(atlas panels and data), `views/auth.js` (login and register over the ambient diorama).

**Realism and life on the map** (`scene.js`, `places.js`, `geo.js`): drop shadows that follow the sun, shore halo, rivers that flow
(Ebre, Segre, Ter, Llobregat...), wind streamlines from the north-west that appear in the wind view, mini skylines on the
main cities, a time-of-day control (morning, noon, evening, night: shadow direction, tint, lit windows) and clouds with
parallax. The peninsula, France and the islands are hand-drawn low-poly outlines (decorative); the 43 counties are real polygons.

**Buttons and motion.** Segmented controls have a sliding thumb; primary buttons sweep a light on hover and press down;
toasts, dialogs and the county card slide in and out; lists stagger in; screens cross-fade (View Transitions API).
Everything respects `prefers-reduced-motion`.

**Relleu.** `scripts/build_relief.py` (es llança a mà, un sol cop) demana les alçades a Open-Meteo Elevation (Copernicus DEM) i desa
`web/public/data/relief.json`; `web/public/js/relief.js` en fa una ombra de relleu (llum des del nord-oest) que `scene.js` posa sobre
la terra i sobre les comarques. Si el fitxer no hi és, el mapa es veu igual, sense relleu.


## Redisseny de l'interfície (branca `otto/web-refactor`)

**Direcció.** Les pàgines de treball són paper càlid i tinta (`--page #f4f1ea`, `--surface #fffefb`); la senyera (or i vermell) només hi surt on vol dir "això és nostre": logo, acció principal, pestanya activa i càrrega. Sol, Vent i Aigua signifiquen sempre la mateixa tecnologia (barres, anells i punts del mateix color). Cap ombra de decoració: les targetes se separen amb una línia fina.

**Pàgines** (`web/public/js/views/`): `overview.js` (Resum: instal·lat, millors i més saturades per tecnologia, recurs mitjà), `user.js` (Rànquing, En tràmit, Comarca, Preferides, Perfil), `map.js` (Atles), `admin.js`.

**Gràfics propis** (`web/public/js/charts.js`, sense Chart.js ni cap dependència): línia amb previsió ratllada i creu de lectura, columnes, dispersió amb zona d'oportunitat, recta de tendència (mínims quadrats) i etiquetes que no es trepitgen, més peces HTML (`meter`, `ring`, `spark`, `stackBar`). Totes tenen consell en passar-hi per sobre, taula oculta per a lectors de pantalla i es redibuixen en canviar la mida. Els punts de la dispersió són enllaços (teclat inclòs).

**Cerca ràpida.** `Ctrl+K` (o `/`) obre una paleta per saltar a qualsevol comarca o pàgina (`palette.js`).

**Atles.** El mapa reserva l'espai dels panells (`scene.inset` / `scene.insetRight`) i s'enquadra a la zona lliure; les cinc millors comarques porten sempre el nom; la fitxa de comarca porta un anell amb la nota. Si l'escena es crea quan el contenidor encara no té mida, l'enquadrament s'ajorna fins que en tingui.

**Fitxers.** `css/app.css` (fitxes, components, pàgines), `css/scene.css` (el diorama), `css/map.css` (atles i login).
