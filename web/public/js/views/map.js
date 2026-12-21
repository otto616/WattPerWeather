// Atles: el mapa d'oportunitats sobre el relleu real de Catalunya (3D). L'alçada i el color de cada comarca són la puntuació triada;
// turbines i plaques marquen la millor tecnologia. Si el navegador no té WebGL, es fa servir el mapa SVG antic.
import { api } from "../api.js";
import { ring } from "../charts.js";
import { loaderHtml } from "../brand.js";
import { icon } from "../icons.js";
import { RAMPS } from "../iso.js";
import { createTerrainScene, webglAvailable } from "../terrain3d.js";
import { onTheme, theme } from "../theme.js";
import { $, TECH_NAME, esc, fmt, ordinal, qualityBox } from "../ui.js";

const TECH = {
  all: { colour: "#14232c", icon: "all" },
  solar: { colour: "#f2a619", icon: "sun" },
  wind: { colour: "#12a38a", icon: "wind" },
  hydro: { colour: "#2d7dd2", icon: "drop" },
};
const LAYERS = { opportunity: "Oportunitat", potential: "Recurs", saturation: "Ja construït" };
const LAYER_HELP = {
  opportunity: "Com més alta la comarca, millor el cas per construir-hi: bon recurs i poc construït.",
  potential: "Com més alta la comarca, més fort és el recurs natural (sol, vent o cabal).",
  saturation: "Com més alta la comarca, més instal·lacions hi ha ja per quilòmetre quadrat.",
};
const PERIODS = { 365: "Darrers 12 mesos", 90: "Darrers 3 mesos", 30: "Darrer mes" };
const TIMES = [["morning", "Matí", "sunrise"], ["noon", "Migdia", "sun"], ["evening", "Tarda", "sunset"], ["night", "Nit", "moon"]];

const settings = { tech: "all", layer: "opportunity", period: "365", time: "noon" };
let geojsonPromise;

const isoDate = (daysAgo) => new Date(Date.now() - daysAgo * 86400000).toISOString().slice(0, 10);
const inkOr = (colour) => (colour === "#14232c" ? "var(--ink)" : colour);

function bestTech(item) {
  return ["solar", "wind", "hydro"].reduce((best, t) =>
    ((item.opportunity?.[t] ?? -1) > (item.opportunity?.[best] ?? -1) ? t : best), "solar");
}

function valueOf(item, tech, layer) {
  if (!item) return null;
  if (layer === "opportunity") return item.opportunity?.[tech] ?? null;
  return item[layer]?.[tech === "all" ? bestTech(item) : tech] ?? null;
}

export async function mapView(main) {
  if (settings.layer !== "opportunity" && settings.tech === "all") settings.tech = "solar";
  let alive = true;
  let scene = null;
  let stopTheme = () => {};
  main.cleanup = () => { alive = false; stopTheme(); scene?.destroy(); };

  main.innerHTML = `<section class="atlas" aria-label="Atles d'oportunitats">
    <div class="atlas-stage scene-stage" id="stage" tabindex="0"
      aria-label="Mapa de Catalunya amb relleu. Arrossega per moure'l, roda o pessiga per fer zoom, clic dret o dos dits per girar-lo, fletxes per desplaçar-te."></div>
    <div class="atlas-loading" id="loading">${loaderHtml("Aixecant Catalunya…")}</div>
    <div class="panel atlas-intro" id="intro">
      <button class="intro-toggle ghost" id="itoggle" aria-expanded="true">${icon("sliders", 16)}Filtres</button>
      <h1>On convé construir ara a Catalunya?</h1>
      <p class="lede">Cada columna és una comarca. Com més alta, més sentit té construir-hi energia renovable.</p>
      <div class="control"><span>Tecnologia</span><div class="seg icons" id="seg-tech" role="group" aria-label="Tecnologia"></div></div>
      <div class="control"><span>Mostra</span><div class="seg" id="seg-layer" role="group" aria-label="Puntuació mostrada"></div></div>
      <div class="control"><label>Dades dels<select id="period">${Object.entries(PERIODS).map(([k, v]) =>
        `<option value="${k}" ${settings.period === k ? "selected" : ""}>${v}</option>`).join("")}</select></label></div>
      <p class="help" id="help"></p>
      <div class="legend" id="legend"></div>
    </div>
    <div class="panel atlas-rank"><h2>Millors comarques <small id="rank-sub"></small></h2><ol class="rank-list" id="rank"></ol></div>
    <div class="panel atlas-quality" id="quality"></div>
    <div class="dock" id="dock" role="toolbar" aria-label="Controls del mapa">
      <button id="zout" aria-label="Allunya" title="Allunya">${icon("minus")}</button>
      <button id="zin" aria-label="Apropa" title="Apropa">${icon("plus")}</button>
      <i class="dock-sep"></i>
      <button id="compass" aria-label="Orienta el mapa al nord" title="Nord amunt"><svg class="needle" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M12 3l4 9h-8z" fill="var(--sol)"/><path d="M12 21l-4-9h8z" fill="currentColor" opacity=".45"/><circle cx="12" cy="12" r="1.6" fill="currentColor"/></svg></button>
      <button id="tilt" aria-pressed="false" aria-label="Vista en planta" title="Planta / perspectiva">${icon("flat")}</button>
      <button id="zfit" aria-label="Mostra tot Catalunya" title="Tot Catalunya">${icon("fit")}</button>
      <i class="dock-sep"></i>
      <div class="tod seg" id="tod" role="group" aria-label="Hora del dia"></div>
    </div>
    <div class="panel atlas-drawer" id="drawer" hidden></div>
    <div class="map-tip" id="tip"></div>
  </section>`;

  const stage = $("#stage");
  geojsonPromise ??= fetch("/data/comarques.geojson").then((r) => r.json());
  const [geojson, ranking] = await Promise.all([
    geojsonPromise,
    api.get("/analytics/opportunity-ranking", { technology: "all", limit: 100, date_from: isoDate(Number(settings.period)) }),
  ]);
  if (!alive) return;
  const items = Object.fromEntries(ranking.items.map((i) => [i.code, i]));

  // the 3D scene needs WebGL and the elevation file; without them the old SVG map is shown
  if (webglAvailable()) {
    try { scene = await createTerrainScene(stage, geojson, { theme: theme(), tod: settings.time }); } catch (error) { console.warn("3D map unavailable, using the flat map", error); scene = null; }
  }
  if (!alive) { scene?.destroy(); return; }
  const flat = !scene;
  if (flat) {
    const { createScene } = await import("../scene.js");
    scene = createScene(stage, geojson);
    scene.setTimeOfDay(settings.time);
  }
  document.body.dataset.map = flat ? "flat" : "3d";
  stopTheme = onTheme((name) => scene.setTheme?.(name));
  const applyInsets = () => {
    const left = window.innerWidth > 860 ? 372 : 0;
    const right = window.innerWidth >= 1280 ? 350 : 0;
    if (scene.setInsets) scene.setInsets(left, right); else { scene.inset = left; scene.insetRight = right; }
  };
  applyInsets();

  // ---- controls (the white thumb of a segmented control slides to the chosen button)
  const segTech = $("#seg-tech");
  const segLayer = $("#seg-layer");
  const segTod = $("#tod");
  const renderControls = () => {
    const techKeys = Object.keys(TECH);
    segTech.style.setProperty("--n", techKeys.length);
    segTech.style.setProperty("--i", techKeys.indexOf(settings.tech));
    segTech.innerHTML = techKeys.map((key) => `<button data-tech="${key}" aria-pressed="${settings.tech === key}" title="${TECH_NAME[key]}"
      ${key === "all" && settings.layer !== "opportunity" ? "disabled" : ""}>${icon(TECH[key].icon, 18)}<span>${key === "all" ? "Totes" : TECH_NAME[key].replace("Minihidràulica", "Hidro")}</span></button>`).join("");
    const layerKeys = Object.keys(LAYERS);
    segLayer.style.setProperty("--n", layerKeys.length);
    segLayer.style.setProperty("--i", layerKeys.indexOf(settings.layer));
    segLayer.innerHTML = layerKeys.map((key) => `<button data-layer="${key}" aria-pressed="${settings.layer === key}">${LAYERS[key]}</button>`).join("");
    segTod.style.setProperty("--n", TIMES.length);
    segTod.style.setProperty("--i", TIMES.findIndex(([k]) => k === settings.time));
    segTod.innerHTML = TIMES.map(([key, label, ic]) => `<button data-time="${key}" aria-pressed="${settings.time === key}" title="${label}" aria-label="${label}">${icon(ic, 17)}</button>`).join("");
    $("#help").textContent = `${LAYER_HELP[settings.layer]} Arrossega el mapa i fes zoom amb la roda.`;
  };

  // ---- estat del mapa -> escena
  const current = (code) => valueOf(items[code], settings.tech, settings.layer);

  function paint(animate = true) {
    const values = {};
    const glyphs = {};
    Object.values(items).forEach((item) => {
      values[item.code] = valueOf(item, settings.tech, settings.layer);
      glyphs[item.code] = settings.tech === "all" ? bestTech(item) : settings.tech;
    });
    // Alçades i colors usen tot el rang de la vista (la millor comarca és la més alta);
    // els números del cartell i dels panells són les puntuacions reals de 0 a 1.
    const top = Math.max(0.05, ...Object.values(values).filter((v) => v !== null));
    Object.keys(values).forEach((code) => { if (values[code] !== null) values[code] /= top; });
    scene.setValues(values, { tech: settings.tech, glyphs, animate });
    const leaders = new Set(Object.values(items).filter((i) => current(i.code) !== null)
      .sort((a, b) => current(b.code) - current(a.code)).slice(0, 5).map((i) => i.code));
    scene.setLeaders?.(leaders);                          // the five best always carry their name
    if (flat) scene.counties.forEach((c) => c.group.classList.toggle("is-top", leaders.has(c.code)));
    scene.setLabelText?.((c) => fmt(current(c.code), 2));
    renderRank();
    renderLegend();
    renderDrawer(scene.selected);
  }

  function renderRank() {
    const sorted = Object.values(items).filter((i) => current(i.code) !== null)
      .sort((a, b) => current(b.code) - current(a.code)).slice(0, 10);
    $("#rank-sub").textContent = `${TECH_NAME[settings.tech].toLowerCase()} · ${LAYERS[settings.layer].toLowerCase()}`;
    const colour = inkOr(TECH[settings.tech].colour);
    $("#rank").innerHTML = sorted.map((item, i) => `<li style="--i:${i}"><button data-code="${item.code}" aria-current="${scene.selected === item.code}">
      <span class="rank-n">${i + 1}</span><span class="rank-name">${esc(item.name)}</span>
      <span class="rank-bar" title="${fmt(current(item.code), 2)}"><i style="--v:${Math.round(current(item.code) * 100)}%;--c:${colour}"></i></span></button></li>`).join("");
  }

  function renderLegend() {
    const stops = RAMPS[settings.tech];
    $("#legend").innerHTML = `<div class="legend-ramp"><div class="bar" style="--ramp:linear-gradient(90deg,${stops.join(",")})"></div>
      <div class="ends"><span>Més baix</span><span>${esc(LAYERS[settings.layer])}</span><span>El millor de Catalunya</span></div></div>
      <div class="legend-key"><i style="--c:#d3dbd8"></i>Sense dades</div>`;
  }

  function renderDrawer(code) {
    const drawer = $("#drawer");
    const item = code && items[code];
    if (!item) { drawer.hidden = true; return; }
    const focus = settings.tech === "all" ? bestTech(item) : settings.tech;
    const total = ["solar", "wind", "hydro"].reduce((s, t) => s + (item.installed_mw?.[t] ?? 0), 0);
    const rank = Object.values(items).filter((i) => current(i.code) !== null)
      .sort((a, b) => current(b.code) - current(a.code)).findIndex((i) => i.code === code) + 1;
    const score = valueOf(item, settings.tech, settings.layer);
    drawer.innerHTML = `<div class="drawer-head"><div><h2>${esc(item.name)}</h2>
        <span class="rank-badge">${rank ? `${ordinal(rank)} de 43 · ${TECH_NAME[settings.tech]}, ${LAYERS[settings.layer].toLowerCase()}` : "Sense dades en aquesta vista"}</span></div>
        <button class="drawer-close icon-btn ghost" id="close" aria-label="Tanca">${icon("close", 16)}</button></div>
      <div class="drawer-score">${ring(score, { size: 72, color: inkOr(TECH[settings.tech].colour) })}
        <div class="what"><b>${LAYERS[settings.layer]}</b>${settings.tech === "all" ? "La millor de les tres tecnologies" : TECH_NAME[settings.tech]}, de 0 a 1</div></div>
      <div class="tech-rows">${["solar", "wind", "hydro"].map((t) => `<div class="tech-row" style="--c:${TECH[t].colour}"><span>${icon(TECH[t].icon, 15)} ${t === "hydro" ? "Hidro" : TECH_NAME[t]}</span>
        <span class="bar"><i style="--v:${Math.round((item.opportunity?.[t] ?? 0) * 100)}%;--c:${TECH[t].colour}"></i></span>
        <b>${fmt(item.opportunity?.[t], 2)}</b></div>`).join("")}</div>
      <div class="facts"><div class="fact"><b>${fmt(item.potential?.[focus], 2)}</b><span>Recurs ${TECH_NAME[focus].toLowerCase()}</span></div>
        <div class="fact"><b>${fmt(item.saturation?.[focus], 2)}</b><span>Ja construït</span></div>
        <div class="fact"><b>${fmt(total, 0)} MW</b><span>Instal·lats</span></div></div>
      <div class="drawer-actions"><a href="#/county/${esc(code)}" style="flex:1"><button class="primary" style="width:100%">Obre ${esc(item.name)}${icon("arrow", 16)}</button></a></div>`;
    drawer.hidden = false;
  }

  // ---- interaccions
  main.addEventListener("click", (event) => {
    const tech = event.target.closest("[data-tech]");
    const layer = event.target.closest("[data-layer]");
    const time = event.target.closest("[data-time]");
    const row = event.target.closest("#rank button");
    if (tech && !tech.disabled) {
      settings.tech = tech.dataset.tech;
      renderControls(); paint();
    } else if (layer) {
      settings.layer = layer.dataset.layer;
      if (settings.layer !== "opportunity" && settings.tech === "all") settings.tech = "solar";
      renderControls(); paint();
    } else if (time) {
      settings.time = time.dataset.time;
      scene.setTimeOfDay(settings.time);
      renderControls();
    } else if (row) {
      scene.select(row.dataset.code);
    } else if (event.target.closest("#close")) scene.select(null);
  });
  $("#period").addEventListener("change", (event) => {
    settings.period = event.target.value;
    main.cleanup?.();
    mapView(main);
  });
  $("#zin").addEventListener("click", () => scene.zoomBy(1.4));
  $("#zout").addEventListener("click", () => scene.zoomBy(1 / 1.4));
  $("#zfit").addEventListener("click", () => (flat ? scene.fit(true, scene.inset, 0.94) : scene.fit(true)));
  $("#compass").addEventListener("click", () => scene.resetNorth?.());
  $("#tilt").addEventListener("click", (event) => {
    const button = event.currentTarget;
    const on = button.getAttribute("aria-pressed") !== "true";
    button.setAttribute("aria-pressed", String(on));
    scene.tilt?.(on);
  });
  if (flat) { $("#compass").hidden = true; $("#tilt").hidden = true; }

  scene.on("select", (county) => { renderDrawer(county?.code); renderRank(); if (county) scene.flyToCounty(county.code, 1.2); });

  const tip = $("#tip");
  const moveTip = (event) => {
    const box = stage.getBoundingClientRect();
    tip.style.left = `${event.clientX - box.left}px`;
    tip.style.top = `${event.clientY - box.top}px`;
  };
  scene.on("hover", (county, event) => {
    if (!county || !event) { tip.classList.remove("on"); return; }
    const value = current(county.code);
    tip.innerHTML = `<b>${esc(county.name)}</b>${value === null ? "sense dades" : fmt(value, 2)}`;
    tip.classList.add("on");
    moveTip(event);
  });
  stage.addEventListener("pointermove", (event) => { if (tip.classList.contains("on")) moveTip(event); });

  const needle = $("#compass .needle");
  scene.on("camera", (camera) => {
    if (flat) stage.firstElementChild?.classList.toggle("show-labels", camera.k >= 0.95);
    else if (needle) needle.style.transform = `rotate(${-(scene.azimuth || 0)}rad)`;
  });

  // ---- qualitat de les dades
  const quality = ranking.data_quality;
  const bad = !quality.complete;
  $("#quality").innerHTML = `<span class="badge ${bad ? "warn" : "good"}">${bad ? "Dades incompletes" : "Dades completes"}</span>
    <button id="qbtn" class="ghost" aria-expanded="false">${icon("info", 15)}Sobre les dades</button>`;
  $("#qbtn").addEventListener("click", (event) => {
    const button = event.currentTarget;
    const open = button.getAttribute("aria-expanded") === "true";
    button.setAttribute("aria-expanded", String(!open));
    const existing = $(".quality-pop");
    if (existing) { existing.classList.add("leaving"); setTimeout(() => existing.remove(), 180); }
    if (!open) {
      const pop = document.createElement("div");
      pop.className = "quality-pop";
      pop.innerHTML = qualityBox(quality);
      $("#quality").appendChild(pop);
    }
  });

  const intro = $("#intro");
  const collapse = (on) => { intro.classList.toggle("collapsed", on); $("#itoggle").setAttribute("aria-expanded", String(!on)); };
  collapse(window.matchMedia("(max-width: 860px)").matches);
  $("#itoggle").addEventListener("click", () => collapse(!intro.classList.contains("collapsed")));

  renderControls();
  paint(true);
  if (flat) scene.fit(false, scene.inset, 0.94); else scene.fit(false);
  requestAnimationFrame(() => $("#loading").classList.add("done"));
}
