// Atlas: the opportunity map as a huge draggable isometric diorama of Catalonia.
// Tile height and colour = the chosen score; wind turbines, solar arrays and weirs mark the best technology.
import { api } from "../api.js";
import { RAMPS, WORLD, iso, topPath } from "../iso.js";
import { createScene } from "../scene.js";
import { $, esc, fmt, qualityBox } from "../ui.js";

const TECH = {
  all: { label: "All three", colour: "#14232c" },
  solar: { label: "Solar", colour: "#f2a619" },
  wind: { label: "Wind", colour: "#12a38a" },
  hydro: { label: "Hydro", colour: "#2d7dd2" },
};
const LAYERS = { opportunity: "Opportunity", potential: "Resource", saturation: "Already built" };
const LAYER_HELP = {
  opportunity: "Tall tiles: good resource and little built yet.",
  potential: "Tall tiles: the strongest natural resource.",
  saturation: "Tall tiles: the most crowded with installations.",
};
const PERIODS = { 365: "Last 12 months", 90: "Last 3 months", 30: "Last month" };

const settings = { tech: "all", layer: "opportunity", period: "365" };
let geojsonPromise;

const isoDate = (daysAgo) => new Date(Date.now() - daysAgo * 86400000).toISOString().slice(0, 10);

function valueOf(item, tech, layer) {
  if (!item) return null;
  if (layer === "opportunity") return item.opportunity?.[tech] ?? null;
  return item[layer]?.[tech === "all" ? bestTech(item) : tech] ?? null;
}

const ordinal = (n) => `${n}${["th", "st", "nd", "rd"][(n % 100 >> 3) ^ 1 && n % 10 < 4 ? n % 10 : 0]}`;

function bestTech(item) {
  return ["solar", "wind", "hydro"].reduce((best, t) =>
    ((item.opportunity?.[t] ?? -1) > (item.opportunity?.[best] ?? -1) ? t : best), "solar");
}

export async function mapView(main) {
  if (settings.layer !== "opportunity" && settings.tech === "all") settings.tech = "solar";
  main.innerHTML = `<section class="atlas" aria-label="Opportunity atlas">
    <div class="atlas-stage scene-stage" id="stage" tabindex="0"
      aria-label="Map of Catalonia. Drag to move, scroll or pinch to zoom, arrow keys to pan, plus and minus to zoom."></div>
    <div class="atlas-loading" id="loading">Raising Catalonia…</div>
    <div class="panel atlas-intro" id="intro">
      <button class="intro-toggle" id="itoggle" aria-expanded="true">Filters</button>
      <h1>Where should Catalonia build next?</h1>
      <p class="lede">Each tile is a county. The taller it stands, the stronger the case for building there.</p>
      <div class="control"><span>Technology</span><div class="seg" id="seg-tech" role="group" aria-label="Technology"></div></div>
      <div class="control"><span>Showing</span><div class="seg" id="seg-layer" role="group" aria-label="Score shown"></div></div>
      <div class="control"><label>Data from<select id="period">${Object.entries(PERIODS).map(([k, v]) =>
        `<option value="${k}" ${settings.period === k ? "selected" : ""}>${v}</option>`).join("")}</select></label></div>
      <p class="small muted" id="help" style="margin-top:12px"></p>
    </div>
    <div class="panel atlas-rank"><h2>Best places <small id="rank-sub"></small></h2><ul class="rank-list" id="rank"></ul></div>
    <div class="panel atlas-quality" id="quality"></div>
    <div class="panel atlas-legend" id="legend"></div>
    <div class="panel atlas-tools">
      <div class="zoom"><button id="zin" aria-label="Zoom in">+</button><button id="zout" aria-label="Zoom out">−</button>
        <button id="zfit" aria-label="Show all of Catalonia"><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M9 2L16 6V12L9 16L2 12V6Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg></button></div>
      <div class="minimap" id="minimap" aria-hidden="true"></div>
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
  const items = Object.fromEntries(ranking.items.map((i) => [i.code, i]));
  const scene = createScene(stage, geojson);
  main.cleanup = () => scene.destroy();

  // ---- controls
  const segTech = $("#seg-tech");
  const segLayer = $("#seg-layer");
  const renderControls = () => {
    segTech.innerHTML = Object.entries(TECH).map(([key, t]) =>
      `<button data-tech="${key}" aria-pressed="${settings.tech === key}" ${key === "all" && settings.layer !== "opportunity" ? "disabled" : ""}>
        <span class="pip"></span>${t.label}</button>`).join("");
    segLayer.innerHTML = Object.entries(LAYERS).map(([key, label]) =>
      `<button data-layer="${key}" aria-pressed="${settings.layer === key}">${label}</button>`).join("");
    $("#help").textContent = `${LAYER_HELP[settings.layer]} Drag the map, scroll to zoom.`;
  };

  // ---- map state -> scene
  function paint(animate = true) {
    const values = {};
    const glyphs = {};
    Object.values(items).forEach((item) => {
      values[item.code] = valueOf(item, settings.tech, settings.layer);
      glyphs[item.code] = settings.tech === "all" ? bestTech(item) : settings.tech;
    });
    // Heights and colours use the full range of the view (the best county is the tallest);
    // the numbers in the tooltip and the panels stay the real 0-1 scores.
    const top = Math.max(0.05, ...Object.values(values).filter((v) => v !== null));
    Object.keys(values).forEach((code) => { if (values[code] !== null) values[code] /= top; });
    scene.setValues(values, { tech: settings.tech, glyphs, animate });
    renderRank();
    renderLegend();
    renderDrawer(scene.selected);
  }

  const current = (code) => valueOf(items[code], settings.tech, settings.layer);

  function renderRank() {
    const sorted = Object.values(items).filter((i) => current(i.code) !== null)
      .sort((a, b) => current(b.code) - current(a.code)).slice(0, 10);
    $("#rank-sub").textContent = `${TECH[settings.tech].label.toLowerCase()} · ${LAYERS[settings.layer].toLowerCase()}`;
    const colour = TECH[settings.tech].colour;
    $("#rank").innerHTML = sorted.map((item, i) => `<li><button data-code="${item.code}" aria-current="${scene.selected === item.code}">
      <span class="rank-n">${i + 1}</span><span class="rank-name">${esc(item.name)}</span>
      <span class="rank-bar" title="${fmt(current(item.code), 2)}"><i style="--v:${Math.round(current(item.code) * 100)}%;--c:${colour}"></i></span></button></li>`).join("");
  }

  function renderLegend() {
    const stops = RAMPS[settings.tech];
    $("#legend").innerHTML = `<div class="legend-ramp"><div class="bar" style="--ramp:linear-gradient(90deg,${stops.join(",")})"></div>
      <div class="ends"><span>Lowest</span><span>${esc(LAYERS[settings.layer])}</span><span>Best in Catalonia</span></div></div>
      <div class="legend-key"><i style="--c:#d3dbd8"></i>No data</div>`;
  }

  function renderDrawer(code) {
    const drawer = $("#drawer");
    const item = code && items[code];
    if (!item) { drawer.hidden = true; return; }
    const focus = settings.tech === "all" ? bestTech(item) : settings.tech;
    const total = ["solar", "wind", "hydro"].reduce((s, t) => s + (item.installed_mw?.[t] ?? 0), 0);
    const rank = Object.values(items).filter((i) => current(i.code) !== null)
      .sort((a, b) => current(b.code) - current(a.code)).findIndex((i) => i.code === code) + 1;
    drawer.innerHTML = `<div class="drawer-head"><div><h2>${esc(item.name)}</h2>
        <span class="rank-badge">${rank ? `${ordinal(rank)} of 43 · ${TECH[settings.tech].label}, ${LAYERS[settings.layer].toLowerCase()}` : "No data for this view"}</span></div>
        <button class="drawer-close" id="close" aria-label="Close">×</button></div>
      <div class="tech-rows">${["solar", "wind", "hydro"].map((t) => `<div class="tech-row"><span>${TECH[t].label}</span>
        <span class="bar"><i style="--v:${Math.round((item.opportunity?.[t] ?? 0) * 100)}%;--c:${TECH[t].colour}"></i></span>
        <b>${fmt(item.opportunity?.[t], 2)}</b></div>`).join("")}</div>
      <div class="facts"><div class="fact"><b>${fmt(item.potential?.[focus], 2)}</b><span>${TECH[focus].label} resource</span></div>
        <div class="fact"><b>${fmt(item.saturation?.[focus], 2)}</b><span>Already built</span></div>
        <div class="fact"><b>${fmt(total, 0)} MW</b><span>Installed</span></div></div>
      <div class="drawer-actions"><a href="#/county/${esc(code)}"><button class="primary" style="width:100%">Open ${esc(item.name)}</button></a></div>`;
    drawer.hidden = false;
  }

  // ---- interactions
  main.addEventListener("click", (event) => {
    const tech = event.target.closest("[data-tech]");
    const layer = event.target.closest("[data-layer]");
    const row = event.target.closest("#rank button");
    if (tech && !tech.disabled) {
      settings.tech = tech.dataset.tech;
      renderControls(); paint();
    } else if (layer) {
      settings.layer = layer.dataset.layer;
      if (settings.layer !== "opportunity" && settings.tech === "all") settings.tech = "solar";
      renderControls(); paint();
    } else if (row) {
      scene.select(row.dataset.code);
      scene.flyToCounty(row.dataset.code);
    } else if (event.target.closest("#close")) scene.select(null);
  });
  $("#period").addEventListener("change", (event) => {
    settings.period = event.target.value;
    mapView(main);
  });
  $("#zin").addEventListener("click", () => scene.zoomBy(1.3));
  $("#zout").addEventListener("click", () => scene.zoomBy(1 / 1.3));
  $("#zfit").addEventListener("click", () => scene.fit(true, 0, 1));

  scene.on("select", (county) => { renderDrawer(county?.code); renderRank(); if (county) scene.flyToCounty(county.code, Math.max(scene.camera.k, 1.1)); });

  const tip = $("#tip");
  scene.on("hover", (county, event) => {
    if (!county || !event) { tip.classList.remove("on"); return; }
    const value = current(county.code);
    tip.innerHTML = `<b>${esc(county.name)}</b>${value === null ? "no data" : fmt(value, 2)}`;
    tip.classList.add("on");
    const box = stage.getBoundingClientRect();
    tip.style.left = `${event.clientX - box.left}px`;
    tip.style.top = `${event.clientY - box.top}px`;
  });
  stage.addEventListener("pointermove", (event) => {
    if (!tip.classList.contains("on")) return;
    const box = stage.getBoundingClientRect();
    tip.style.left = `${event.clientX - box.left}px`;
    tip.style.top = `${event.clientY - box.top}px`;
  });

  scene.on("camera", (camera) => {
    stage.firstElementChild.classList.toggle("show-labels", camera.k >= 0.95);
    drawMinimapView(camera);
  });

  // ---- minimap
  const mm = $("#minimap");
  mm.innerHTML = `<svg viewBox="0 0 ${WORLD.w} ${WORLD.h}" preserveAspectRatio="xMidYMid meet">
    <rect class="mm-sea" width="${WORLD.w}" height="${WORLD.h}" rx="40"/><g id="mm-c"></g><path class="mm-view" id="mm-v"/></svg>`;
  const mmCounties = {};
  scene.counties.forEach((c) => {
    const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
    p.setAttribute("d", topPath(c.rings, 0));
    $("#mm-c", mm).appendChild(p);
    mmCounties[c.code] = p;
  });
  scene.on("update", (counties) => counties.forEach((c) => { mmCounties[c.code].style.fill = c.colour; }));
  function drawMinimapView(camera) {
    const box = stage.getBoundingClientRect();
    const x0 = -camera.x / camera.k;
    const y0 = -camera.y / camera.k;
    const w = box.width / camera.k;
    const h = box.height / camera.k;
    $("#mm-v", mm).setAttribute("d", `M${x0} ${y0}h${w}v${h}h${-w}Z`);
  }
  const mmMove = (event) => {
    const svg = mm.firstElementChild;
    const rect = svg.getBoundingClientRect();
    const scale = Math.max(WORLD.w / rect.width, WORLD.h / rect.height);
    const ox = (rect.width - WORLD.w / scale) / 2;
    const oy = (rect.height - WORLD.h / scale) / 2;
    scene.setCamera((event.clientX - rect.left - ox) * scale, (event.clientY - rect.top - oy) * scale);
  };
  mm.addEventListener("pointerdown", (event) => { mm.setPointerCapture(event.pointerId); mmMove(event); mm.onpointermove = mmMove; });
  mm.addEventListener("pointerup", () => { mm.onpointermove = null; });

  // ---- data quality
  const quality = ranking.data_quality;
  const bad = !quality.complete;
  $("#quality").innerHTML = `<span class="badge ${bad ? "warn" : "good"}">${bad ? "Data incomplete" : "Data complete"}</span>
    <button id="qbtn" aria-expanded="false">About the data</button>`;
  $("#qbtn").addEventListener("click", (event) => {
    const open = event.currentTarget.getAttribute("aria-expanded") === "true";
    event.currentTarget.setAttribute("aria-expanded", String(!open));
    $(".quality-pop")?.remove();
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
  scene.fit(false, 0, 1.45);
  requestAnimationFrame(() => $("#loading").classList.add("done"));
  // draw the whole territory once, then let the tiles rise
  drawMinimapView(scene.camera);
}
