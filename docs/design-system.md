# Web design system

**Idea.** Catalonia is a table-top diorama seen in isometric view. Every county is a tile whose
**height and colour are the score** (opportunity, resource or "already built"), so the map is also the chart.
The logo is the same cube: its three faces are the three technologies.

| Token | Value | Use |
|---|---|---|
| Ink | `#14232c` | text, active controls, the base of every surface |
| Fog / Paper | `#edf1f1` / `#fafbfa` | page and panels |
| Sol (solar) | `#f2a619` | solar, primary buttons, focus ring |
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
