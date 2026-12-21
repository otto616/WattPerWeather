// Views for every registered user: ranking, pipeline, county page, favourites, profile (the map lives in map.js).
import { api, session } from "../api.js";
import { columnChart, lineChart, meter, ring, scatterChart } from "../charts.js";
import { icon } from "../icons.js";
import { createScene } from "../scene.js";
import { createTerrainScene, webglAvailable } from "../terrain3d.js";
import { onTheme, theme } from "../theme.js";
import { $, TECH_COLOUR, TECH_NAME, esc, fmt, ordinal, qualityBox, showError, toast } from "../ui.js";

const TECH_ICON = { solar: "sun", wind: "wind", hydro: "drop" };
const TECHS = ["solar", "wind", "hydro"];

// Interpretació de la correlació de Pearson (l'API la dóna en anglès).
function corrText(r) {
  if (r === null || r === undefined) return "No hi ha prou dades per calcular-la.";
  const a = Math.abs(r);
  if (a < 0.2) return "Cap relació clara: les instal·lacions no es posen on hi ha més recurs.";
  const kind = a < 0.5 ? "feble" : a < 0.8 ? "moderada" : "forta";
  return r > 0 ? `Relació ${kind}: es construeix més on el recurs és millor.` : `Relació ${kind} inversa: es construeix més on el recurs és pitjor.`;
}
const state = { technology: "solar", dateFrom: "", dateTo: "" };
const periodQuery = () => ({ date_from: state.dateFrom || undefined, date_to: state.dateTo || undefined });

const periodInputs = () => `<label>Des de <input type="date" name="date_from" value="${state.dateFrom}"></label>
  <label>Fins a <input type="date" name="date_to" value="${state.dateTo}"></label>`;

function techSeg(current, name = "technology", keys = TECHS) {
  return `<div class="seg" role="group" aria-label="Tecnologia" style="--n:${keys.length};--i:${keys.indexOf(current)}">${keys.map((key) =>
    `<button data-seg="${name}" data-value="${key}" data-tech="${key}" aria-pressed="${current === key}">${icon(TECH_ICON[key], 16)}${key === "hydro" ? "Hidro" : TECH_NAME[key]}</button>`).join("")}</div>`;
}

function bindFilters(root, onChange) {
  root.querySelectorAll(".page-tools input, .page-tools select").forEach((el) => el.addEventListener("change", () => {
    state[{ date_from: "dateFrom", date_to: "dateTo" }[el.name] || el.name] = el.value;
    onChange();
  }));
  root.querySelectorAll("[data-seg]").forEach((button) => button.addEventListener("click", () => {
    state[button.dataset.seg] = button.dataset.value;
    onChange();
  }));
}

/**
 * A sortable table. columns: [{key, label, num?, sort: row => value, cell: row => html}].
 * Returns {filter(fn)} so a search box can narrow the rows without redrawing the page.
 */
function dataTable(host, columns, rows, { sortKey, dir = -1, link = (r) => `#/county/${r.code}`, empty = "Cap resultat." } = {}) {
  let key = sortKey;
  let direction = dir;
  let visible = () => true;
  const draw = () => {
    const col = columns.find((c) => c.key === key);
    const list = rows.filter(visible).sort((a, b) => {
      const x = col.sort(a); const y = col.sort(b);
      if (x === y) return 0;
      if (x === null || x === undefined) return 1;
      if (y === null || y === undefined) return -1;
      return (typeof x === "string" ? x.localeCompare(y, "ca") : x - y) * direction;
    });
    host.innerHTML = `<table><thead><tr>${columns.map((c) => `<th class="${c.num ? "num" : ""}" aria-sort="${c.key === key ? (direction > 0 ? "ascending" : "descending") : "none"}">
      <button class="sort" data-key="${c.key}">${esc(c.label)}</button></th>`).join("")}</tr></thead>
      <tbody>${list.length ? list.map((r) => `<tr class="clickable" data-href="${esc(link(r))}">${columns.map((c) => `<td class="${c.num ? "num" : ""}">${c.cell(r)}</td>`).join("")}</tr>`).join("")
    : `<tr><td colspan="${columns.length}" class="muted">${esc(empty)}</td></tr>`}</tbody></table>`;
  };
  host.addEventListener("click", (event) => {
    const sort = event.target.closest("button.sort");
    if (sort) {
      direction = sort.dataset.key === key ? -direction : (columns.find((c) => c.key === sort.dataset.key).num ? -1 : 1);
      key = sort.dataset.key;
      draw();
      return;
    }
    const row = event.target.closest("tr[data-href]");
    if (row && !event.target.closest("a")) location.hash = row.dataset.href;
  });
  draw();
  return { filter(fn) { visible = fn; draw(); } };
}

const medianOf = (values) => {
  const v = values.slice().sort((a, b) => a - b);
  return v.length ? (v.length % 2 ? v[(v.length - 1) / 2] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2) : 0;
};

// ---------------------------------------------------------------- ranking
export async function ranking(main) {
  const tech = TECHS.includes(state.technology) ? state.technology : "solar";
  state.technology = tech;
  const colour = TECH_COLOUR[tech];
  main.innerHTML = `<header class="page-head"><div><h1>Rànquing</h1>
      <p class="lede">Recurs natural i què hi ha construït, comarca per comarca.</p></div>
      <div class="page-tools">${techSeg(tech)}${periodInputs()}</div></header><div id="body" class="t-${tech}"></div>`;
  bindFilters(main, () => ranking(main));

  const data = await api.get("/analytics/potential-vs-installed", { technology: tech, ...periodQuery() });
  const items = data.items.filter((i) => i.potential !== null);
  const sorted = items.slice().sort((a, b) => b.opportunity - a.opportunity);
  const totalMw = items.reduce((s, i) => s + (i.installed_mw || 0), 0);
  const mean = items.length ? items.reduce((s, i) => s + i.potential, 0) / items.length : null;
  const r = data.correlation.pearson_r;
  const medPotential = medianOf(items.map((i) => i.potential));
  const medSaturation = medianOf(items.map((i) => i.saturation));
  const top = new Set(sorted.slice(0, 4).map((i) => i.code));
  const biggest = new Set(items.slice().sort((a, b) => (b.installed_mw || 0) - (a.installed_mw || 0)).slice(0, 2).map((i) => i.code));
  const densest = new Set(items.slice().sort((a, b) => (b.density_mw_km2 || 0) - (a.density_mw_km2 || 0)).slice(0, 3).map((i) => i.code));
  const label = TECH_NAME[tech].toLowerCase();

  $("#body").innerHTML = `
    <div class="grid kpis">
      <div class="stat t-${tech}"><div class="label">Comarques amb dades</div><div class="value">${items.length}<small>de ${data.items.length}</small></div><div class="sub">Les altres no tenen dades de clima</div></div>
      <div class="stat t-${tech}"><div class="label">Recurs mitjà</div><div class="value">${fmt(mean, 2)}</div><div class="sub">De 0 (el pitjor) a 1 (el millor de Catalunya)</div></div>
      <div class="stat t-${tech}"><div class="label">Potència instal·lada</div><div class="value">${fmt(totalMw, 0)}<small>MW</small></div><div class="sub">${esc(TECH_NAME[tech])}, segons l'ICAEN</div></div>
      <div class="stat t-${tech}"><div class="label">Hi ha relació amb el recurs?</div><div class="value">r = ${fmt(r, 2)}</div><div class="sub">${esc(corrText(r))}</div></div></div>

    <div class="grid wide section">
      <section class="card"><h2>On convé construir energia ${esc(label)}?</h2>
        <p class="hint">Cada punt és una comarca; com més gran, més MW hi ha. A la dreta hi ha més recurs i a baix hi ha menys construït: l'ombra verda és la zona d'oportunitat.</p>
        <div id="quadrant" style="margin-top:10px"></div></section>
      <section class="card"><h2>Les 10 millors</h2><p class="hint">Oportunitat = recurs × (1 − saturació)</p>
        <ol class="rrows" style="margin-top:8px">${sorted.slice(0, 10).map((c, i) => `<li class="rrow"><span class="n">${i + 1}</span>
          <a href="#/county/${esc(c.code)}">${esc(c.name)}</a>${meter(c.opportunity, { color: colour })}<b>${fmt(c.opportunity, 2)}</b></li>`).join("")}</ol></section></div>

    <div class="grid two top section">
      <section class="card"><h2>La potència instal·lada segueix el recurs?</h2>
        <p class="hint"><b>r de Pearson = ${fmt(r, 3)}</b> sobre ${data.correlation.counties} comarques. ${esc(corrText(r))}</p>
        <div id="corr" style="margin-top:10px"></div></section>
      <section class="card"><h2>Com es llegeix</h2><div class="stack small" style="margin-top:10px">
        <p><b>Recurs</b> (0–1). Com de bo és el sol, el vent o el cabal dels rius, comparat amb la resta de comarques.</p>
        <p><b>Saturació</b> (0–1). Els MW per quilòmetre quadrat que ja hi ha, comparats amb les comarques més plenes.</p>
        <p><b>Oportunitat</b> (0–1). Recurs × (1 − saturació): alta quan hi ha molt recurs i poc construït.</p>
        <p class="muted">És una guia per comparar comarques, no un estudi d'inversió: no hi entren el terreny, la xarxa elèctrica ni els permisos.</p></div></section></div>

    <section class="card section"><div class="table-tools"><h2>Totes les comarques</h2>
      <input type="search" id="q" placeholder="Cerca una comarca" aria-label="Cerca una comarca" autocomplete="off"></div>
      <div class="table-wrap" id="table"></div></section>
    <div style="margin-top:20px">${qualityBox(data.data_quality)}</div>`;

  scatterChart($("#quadrant"), {
    points: items.map((i) => ({ x: i.potential, y: i.saturation, r: Math.min(15, 5 + Math.sqrt(i.installed_mw || 0) * 0.5), name: i.name, code: i.code, item: i })),
    color: colour, height: 400, xDomain: [0, 1], yDomain: [0, 1], xLabel: `Recurs ${label} (0–1)`, yLabel: "Ja construït (0–1)",
    zone: { x0: medPotential, x1: 1, y0: 0, y1: medSaturation, label: "Per construir" },
    labelIf: (p) => top.has(p.code) || biggest.has(p.code), onSelect: (p) => { location.hash = `#/county/${p.code}`; },
    tooltip: (p) => `<div class="thead">${esc(p.name)}</div>
      <div class="trow"><span>Recurs</span><b>${fmt(p.item.potential)}</b></div><div class="trow"><span>Ja construït</span><b>${fmt(p.item.saturation)}</b></div>
      <div class="trow"><span>Instal·lat</span><b>${fmt(p.item.installed_mw, 1)} MW</b></div><div class="trow"><span>Oportunitat</span><b>${fmt(p.item.opportunity)}</b></div>`,
  });
  scatterChart($("#corr"), {
    points: items.filter((i) => i.density_mw_km2 !== null).map((i) => ({ x: i.potential, y: i.density_mw_km2, r: 5.5, name: i.name, code: i.code, item: i })),
    color: colour, height: 320, trend: true, xDomain: [0, 1], xLabel: `Recurs ${label} (0–1)`, yLabel: "MW instal·lats per km²",
    labelIf: (p) => densest.has(p.code),
    yFormat: (v) => fmt(v, v < 1 ? 2 : 1), onSelect: (p) => { location.hash = `#/county/${p.code}`; },
    tooltip: (p) => `<div class="thead">${esc(p.name)}</div><div class="trow"><span>Recurs</span><b>${fmt(p.item.potential)}</b></div>
      <div class="trow"><span>Densitat</span><b>${fmt(p.item.density_mw_km2, 3)} MW/km²</b></div>`,
  });

  const table = dataTable($("#table"), [
    { key: "name", label: "Comarca", sort: (r) => r.name, cell: (r) => `<a class="name" href="#/county/${esc(r.code)}">${esc(r.name)}</a>` },
    { key: "potential", label: "Recurs", num: true, sort: (r) => r.potential, cell: (r) => (r.potential === null ? "–" : `<div class="row" style="justify-content:flex-end;flex-wrap:nowrap;gap:10px">${meter(r.potential, { color: colour })
      .replace('class="meter"', 'class="meter" style="width:64px"')}<span style="min-width:34px">${fmt(r.potential)}</span></div>`) },
    { key: "installed", label: "MW instal·lats", num: true, sort: (r) => r.installed_mw, cell: (r) => fmt(r.installed_mw, 1) },
    { key: "density", label: "MW/km²", num: true, sort: (r) => r.density_mw_km2, cell: (r) => fmt(r.density_mw_km2, 3) },
    { key: "saturation", label: "Saturació", num: true, sort: (r) => r.saturation, cell: (r) => fmt(r.saturation) },
    { key: "opportunity", label: "Oportunitat", num: true, sort: (r) => r.opportunity, cell: (r) => (r.opportunity === null ? '<span class="muted">sense dades</span>' : `<b>${fmt(r.opportunity)}</b>`) },
  ], data.items, { sortKey: "opportunity" });
  $("#q").addEventListener("input", (event) => {
    const q = event.target.value.trim().toLowerCase();
    table.filter((r) => !q || r.name.toLowerCase().includes(q));
  });
}

// --------------------------------------------------------------- pipeline
const VERDICT = {
  well_placed: { cls: "good", label: "Ben situat", help: "Molt recurs natural a la comarca." },
  untapped: { cls: "warn", label: "Sense aprofitar", help: "Hi ha recurs però gairebé no s'hi construeix." },
  weak_resource: { cls: "bad", label: "Recurs feble", help: "Es planifica on hi ha poc recurs." },
  none: { cls: "", label: "Res previst", help: "" },
  unknown: { cls: "", label: "Sense dades de clima", help: "" },
};

export async function pipeline(main) {
  const tech = ["solar", "wind"].includes(state.pipelineTech) ? state.pipelineTech : "wind";
  main.innerHTML = `<header class="page-head"><div><h1>Projectes en tràmit</h1>
      <p class="lede">Parcs eòlics i plantes solars encara en tràmit o autoritzats (ICAEN), comparats amb el recurs natural de la comarca (Open-Meteo).</p></div>
      <div class="page-tools">${techSeg(tech, "pipelineTech", ["wind", "solar"])}${periodInputs()}</div></header><div id="body" class="t-${tech}"></div>`;
  bindFilters(main, () => pipeline(main));
  const data = await api.get("/analytics/pipeline", { technology: tech, ...periodQuery() });
  const colour = TECH_COLOUR[tech];
  const withPipe = data.items.filter((i) => i.pipeline_mw > 0).sort((a, b) => b.pipeline_mw - a.pipeline_mw);
  const counts = Object.fromEntries(Object.keys(VERDICT).map((k) => [k, data.items.filter((i) => i.verdict === k).length]));
  const maxMw = Math.max(1, ...withPipe.map((i) => i.pipeline_mw));
  const filters = ["all", "well_placed", "untapped", "weak_resource"];

  $("#body").innerHTML = `
    <div class="grid kpis">
      <div class="stat t-${tech}"><div class="label">MW en tràmit</div><div class="value">${fmt(data.summary.pipeline_mw, 0)}<small>MW</small></div><div class="sub">${withPipe.length} comarques amb projectes</div></div>
      <div class="stat t-${tech}"><div class="label">Recurs ponderat per MW</div><div class="value">${fmt(data.summary.mw_weighted_potential)}</div><div class="sub">1 = tots els MW a la millor comarca</div></div>
      <div class="stat t-${tech}"><div class="label">Es construeix on hi ha recurs?</div><div class="value">r = ${fmt(data.summary.pearson_r_potential_vs_pipeline, 2)}</div><div class="sub">${esc(corrText(data.summary.pearson_r_potential_vs_pipeline))}</div></div></div>
    <div class="grid wide section">
      <section class="card"><h2>MW en tràmit per comarca</h2><p class="hint">El color de la barra és el veredicte; la xifra és la potència.</p>
        <ol class="rrows" style="margin-top:10px">${withPipe.slice(0, 14).map((i) => {
    const v = VERDICT[i.verdict];
    const c = { good: "#12a38a", warn: "#f2a619", bad: "#d6473c" }[v.cls] || "#8a98a0";
    return `<li class="rrow" style="grid-template-columns:22px minmax(110px,170px) minmax(60px,1fr) 70px"><span class="n"></span><a href="#/county/${esc(i.code)}">${esc(i.name)}</a>
      ${meter(i.pipeline_mw, { color: c, max: maxMw })}<b>${fmt(i.pipeline_mw, 0)} MW</b></li>`;
  }).join("") || '<li class="muted">Cap comarca té projectes en tràmit amb aquests filtres.</li>'}</ol>
        <div class="legend-inline"><span><span class="badge good">Ben situat</span></span><span><span class="badge warn">Sense aprofitar</span></span><span><span class="badge bad">Recurs feble</span></span></div></section>
      <section class="card"><h2>Com es llegeix el veredicte</h2><div class="stack small" style="margin-top:10px">
        ${["well_placed", "untapped", "weak_resource"].map((k) => `<p><span class="badge ${VERDICT[k].cls}">${VERDICT[k].label}</span> ${VERDICT[k].help}</p>`).join("")}
        <p class="muted">El veredicte compara el recurs de la comarca amb els MW que s'hi tramiten. No diu si un projecte concret és bo o dolent.</p></div></section></div>
    <section class="card section"><div class="table-tools"><h2>Per comarca</h2>
      <div class="chips" role="group" aria-label="Filtra per veredicte">${filters.map((k) => `<button class="chip" data-v="${k}" aria-pressed="${k === "all"}">${k === "all" ? "Totes" : VERDICT[k].label} <b>${k === "all" ? data.items.length : counts[k]}</b></button>`).join("")}</div></div>
      <div class="table-wrap" id="table"></div></section>
    <div style="margin-top:20px">${qualityBox(data.data_quality)}</div>`;

  const table = dataTable($("#table"), [
    { key: "name", label: "Comarca", sort: (r) => r.name, cell: (r) => `<a class="name" href="#/county/${esc(r.code)}">${esc(r.name)}</a>` },
    { key: "potential", label: "Recurs", num: true, sort: (r) => r.potential, cell: (r) => fmt(r.potential) },
    { key: "pipeline", label: "MW en tràmit", num: true, sort: (r) => r.pipeline_mw, cell: (r) => fmt(r.pipeline_mw, 1) },
    { key: "installed", label: "MW instal·lats", num: true, sort: (r) => r.installed_mw, cell: (r) => fmt(r.installed_mw, 1) },
    { key: "verdict", label: "Veredicte", sort: (r) => VERDICT[r.verdict].label, cell: (r) => `<span class="badge ${VERDICT[r.verdict].cls}">${VERDICT[r.verdict].label}</span>` },
  ], data.items, { sortKey: "pipeline" });
  main.querySelector(".chips").addEventListener("click", (event) => {
    const chip = event.target.closest(".chip");
    if (!chip) return;
    main.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-pressed", String(c === chip)));
    table.filter((r) => chip.dataset.v === "all" || r.verdict === chip.dataset.v);
  });
}

// ----------------------------------------------------------------- county
let geojsonPromise;

// The county seen from above on the real relief: the county stands out, the rest of Catalonia is a quiet grey.
async function heroScene(main, code, profile) {
  geojsonPromise ??= fetch("/data/comarques.geojson").then((r) => r.json());
  const geojson = await geojsonPromise;
  const host = main.querySelector("#hero");
  if (!host) return;
  const best = TECHS.reduce((a, t) => ((profile.opportunity[t] ?? -1) > (profile.opportunity[a] ?? -1) ? t : a), "solar");
  let scene = null;
  if (webglAvailable()) {
    try { scene = await createTerrainScene(host, geojson, { interactive: false, ambient: true, theme: theme(), pixelRatio: 1.3 }); } catch (error) { console.warn("3D map unavailable", error); }
  }
  if (!main.contains(host)) { scene?.destroy(); return; }
  const previous = main.cleanup;
  if (scene) {
    const values = {};
    geojson.features.forEach((f) => { values[f.properties.code] = f.properties.code === code ? Math.max(0.35, profile.opportunity[best] ?? 0.5) : null; });
    scene.setValues(values, { tech: best, glyphs: { [code]: best }, animate: false });
    scene.focusInstantly(code);
    const stop = onTheme((name) => scene.setTheme(name));
    main.cleanup = () => { previous?.(); stop(); scene.destroy(); };
    return;
  }
  scene = createScene(host, geojson, { interactive: false, ambient: true });
  const values = {};
  geojson.features.forEach((f) => { values[f.properties.code] = f.properties.code === code ? 0.42 : 0.05; });
  scene.setValues(values, { tech: "all", glyphs: { [code]: best } });
  scene.setTimeOfDay("noon");
  scene.fit(false, 0, 1);
  setTimeout(() => scene.flyToCounty(code, 0.95), 250);
  main.cleanup = () => { previous?.(); scene.destroy(); };
}

const seriesOf = (weather, key) => weather.series.map((p) => ({ x: p.period_start, y: p[key], forecast: Boolean(p.is_forecast) }));
const peak = (points) => points.reduce((best, p) => ((p.y ?? -1) > (best?.y ?? -1) ? p : best), null);
const STATUS = { in_service: ["good", "En servei"], rejected: ["bad", "Rebutjat"] };

export async function county(main, code) {
  const [profile, weather, favorites, summary] = await Promise.all([
    api.get(`/analytics/counties/${code}/profile`, periodQuery()),
    api.get(`/analytics/counties/${code}/weather`, { granularity: "month", include_forecast: true, ...periodQuery() }),
    api.get("/me/favorites"),
    api.get("/analytics/summary", { top: 1 }).catch(() => null),
  ]);
  const fav = favorites.items.find((f) => f.county_code === code);
  const c = profile.county;
  const res = profile.resource;
  const avg = summary?.catalonia_average || {};
  const technologies = (t) => TECH_NAME[t];

  const tcard = (t, n) => `<article class="card tcard t-${t}" style="--i:${n}"><div class="tcard-top">${ring(profile.opportunity[t], { color: TECH_COLOUR[t], size: 80 })}
      <div><h3>${icon(TECH_ICON[t], 18)}${technologies(t)}</h3><div class="rk">${profile.rank[t] ? `${ordinal(profile.rank[t])} de 43 en oportunitat` : "Sense dades"}</div></div></div>
    <div class="tcard-rows"><div><span>Recurs</span>${meter(profile.potential[t], { color: TECH_COLOUR[t] })}<b>${fmt(profile.potential[t])}</b></div>
      <div><span>Ja construït</span>${meter(profile.saturation[t], { color: "#8a98a0" })}<b>${fmt(profile.saturation[t])}</b></div></div>
    <p class="mw"><b>${fmt(profile.installed_mw[t], 1)} MW</b> instal·lats</p></article>`;

  const bullet = (tech, name, value, mean, unit, digits = 1) => {
    const max = Math.max(value ?? 0, mean ?? 0) * 1.25 || 1;
    const delta = value !== null && value !== undefined && mean ? Math.round((value / mean - 1) * 100) : null;
    return `<div class="bullet t-${tech}"><span class="what">${icon(TECH_ICON[tech], 17)}${name}</span>
      ${meter(value ?? 0, { color: TECH_COLOUR[tech], marker: mean ?? null, max })}
      <span class="val"><b>${fmt(value, digits)}</b> ${unit}<small>${delta === null ? "" : `${delta >= 0 ? "+" : "−"}${Math.abs(delta)} % respecte de la mitjana`}</small></span></div>`;
  };

  main.innerHTML = `<section class="county-head"><div class="county-hero" id="hero" aria-hidden="true"></div>
      <div class="county-title"><a class="back" href="#/map">${icon("map", 16)}Torna a l'atles</a><h1>${esc(c.name)}</h1>
      <p class="county-facts"><span>Capital: <b>${esc(c.capital)}</b></span><span><b>${fmt(c.area_km2, 0)}</b> km²</span><span>Lloc global <b>${profile.rank.all ?? "–"}</b> de 43</span></p>
      <button id="follow" class="${fav ? "ghost" : "primary"}">${icon("star", 16)}${fav ? "Ho segueixes" : "Segueix aquesta comarca"}</button></div></section>

    <section class="section"><div class="section-head"><h2>On convé construir</h2><span class="hint">Oportunitat de 0 a 1 per tecnologia</span></div>
      <div class="grid three">${TECHS.map(tcard).join("")}</div></section>

    <section class="section"><div class="section-head"><h2>El recurs, comparat amb Catalunya</h2><span class="hint">La ratlla negra és la mitjana de les 43 comarques</span></div>
      <div class="card"><div class="bullets">
        ${bullet("solar", "Radiació solar", res.radiation_mj_m2_day, avg.radiation_mj_m2_day, "MJ/m²/dia")}
        ${bullet("wind", "Potència del vent", res.wind_power_density_w_m2, avg.wind_power_density_w_m2, "W/m²", 0)}
        ${bullet("hydro", "Cabal del riu principal", res.river_discharge_m3s, avg.river_discharge_m3s, "m³/s")}
        ${bullet("hydro", "Pluja", res.precipitation_mm_year, avg.precipitation_mm_year, "mm/any", 0)}</div>
        <p class="hint" style="margin-top:14px">Vent mitjà: ${fmt(res.wind_mean_kmh)} km/h · Neu: ${fmt(res.snowfall_cm_year, 0)} cm/any</p></div></section>

    <section class="section"><div class="section-head"><h2>Història del clima</h2><span class="hint">Mitjana mensual; la part discontínua és previsió</span></div>
      <div class="grid three">${[["rad", "Radiació solar", "radiation_mj_m2", "MJ/m²/dia", "solar"], ["wind", "Velocitat mitjana del vent", "wind_mean_kmh", "km/h", "wind"],
    ["river", "Cabal del riu principal", "river_discharge_m3s", "m³/s", "hydro"]].map(([id, title, key, unit, t], n) => {
    const top = peak(seriesOf(weather, key));
    return `<section class="card" style="--i:${n}"><h3>${title}</h3><p class="hint">${top ? `Màxim: ${fmt(top.y, 1)} ${unit} (${new Date(top.x).toLocaleDateString("ca-ES", { month: "long", year: "numeric" })})` : "Sense dades"}</p>
      <div id="c-${id}" style="margin-top:8px"></div></section>`;
  }).join("")}</div></section>

    <section class="section"><div class="section-head"><h2>Potència instal·lada al llarg del temps</h2><span class="hint">Font: ICAEN</span></div>
      <div class="grid two">
        <section class="card"><h3>Nou solar d'autoconsum per any</h3><p class="hint">MW instal·lats cada any</p><div id="c-self" style="margin-top:8px"></div></section>
        <section class="card"><h3>Centrals del registre de producció</h3><p class="hint">MW acumulats; el registre s'acaba el 2023</p><div id="c-reg" style="margin-top:8px"></div></section></div></section>

    <section class="card section"><div class="table-tools"><h2>Parcs eòlics i plantes solars (${profile.projects.length})</h2><div class="chips" id="pchips" role="group" aria-label="Filtra per estat"></div></div>
      <div class="table-wrap" id="projects"></div></section>
    <div style="margin-top:20px">${qualityBox(profile.data_quality)}</div>
    <dialog id="dlg"><form method="dialog" id="favform"><h2>Segueix ${esc(c.name)}</h2>
      <label>Nota <input name="note" maxlength="280" value="${esc(fav?.note || "")}"></label>
      <label>Avisa'm quan <select name="alert_metric"><option value="">sense alerta</option>
        ${Object.entries({ opportunity_all: "l'oportunitat global", opportunity_solar: "l'oportunitat solar", opportunity_wind: "l'oportunitat eòlica", opportunity_hydro: "l'oportunitat hidro" }).map(([m, label]) =>
    `<option value="${m}" ${fav?.alert_metric === m ? "selected" : ""}>${label}</option>`).join("")}</select></label>
      <label>arribi almenys a <input name="alert_threshold" type="number" min="0" max="1" step="0.05" value="${fav?.alert_threshold ?? 0.5}"></label>
      <div class="row"><button class="primary" value="save">Desa</button>${fav ? '<button value="remove" class="danger">Deixa de seguir</button>' : ""}
      <button value="cancel">Cancel·la</button></div></form></dialog>`;

  heroScene(main, code, profile);
  document.getElementById("crumb").textContent = `Comarca · ${c.name}`;

  const line = (id, key, unit, t, name) => lineChart($(`#${id}`), { series: [{ name, color: TECH_COLOUR[t], points: seriesOf(weather, key) }], unit, height: 190,
    format: (v) => fmt(v, 1), label: name });
  line("c-rad", "radiation_mj_m2", "MJ/m²/dia", "solar", "Radiació solar");
  line("c-wind", "wind_mean_kmh", "km/h", "wind", "Vent mitjà");
  line("c-river", "river_discharge_m3s", "m³/s", "hydro", "Cabal del riu");

  const self = (profile.capacity_trend["self_consumption:solar"] || []).filter((p) => p.year);
  columnChart($("#c-self"), { data: self.map((p) => ({ x: p.year, y: p.capacity_mw })), color: TECH_COLOUR.solar, unit: "MW", label: "Autoconsum solar", format: (v) => fmt(v, 1), height: 200 });
  const regTechs = TECHS.filter((t) => profile.capacity_trend[`production_register:${t}`]);
  const years = [...new Set(regTechs.flatMap((t) => profile.capacity_trend[`production_register:${t}`].map((p) => p.year)))].sort();
  lineChart($("#c-reg"), { height: 200, unit: "MW", format: (v) => fmt(v, 1), label: "Registre de producció",
    series: regTechs.map((t) => {
      const byYear = Object.fromEntries(profile.capacity_trend[`production_register:${t}`].map((p) => [p.year, p.capacity_mw]));
      return { name: TECH_NAME[t], color: TECH_COLOUR[t], points: years.map((y) => ({ x: y, y: byYear[y] ?? null })) };
    }) });

  const projects = profile.projects;
  const groups = { all: projects, in_service: projects.filter((p) => p.status === "in_service"), rejected: projects.filter((p) => p.status === "rejected"),
    pending: projects.filter((p) => p.status !== "in_service" && p.status !== "rejected") };
  const names = { all: "Tots", in_service: "En servei", pending: "En tràmit", rejected: "Rebutjats" };
  $("#pchips").innerHTML = Object.keys(names).filter((k) => k === "all" || groups[k].length).map((k) =>
    `<button class="chip" data-g="${k}" aria-pressed="${k === "all"}">${names[k]} <b>${groups[k].length}</b></button>`).join("");
  const drawProjects = (list) => {
    $("#projects").innerHTML = list.length ? `<table><thead><tr><th>Nom</th><th>Tipus</th><th>Municipi</th><th class="num">MW aquí</th><th>Estat</th><th>Titular</th></tr></thead><tbody>${list.map((p) => {
      const [cls, text] = STATUS[p.status] || ["warn", p.status_raw];
      return `<tr><td class="name">${esc(p.name)}</td><td>${esc(p.technology)}</td><td>${esc(p.municipality)}</td><td class="num">${fmt(p.capacity_mw, 2)}</td>
        <td><span class="badge ${cls}">${esc(p.status === "in_service" || p.status === "rejected" ? text : p.status_raw)}</span></td><td class="small">${esc(p.holder)}</td></tr>`;
    }).join("")}</tbody></table>` : '<p class="muted" style="padding:8px 0">No hi consten parcs eòlics ni plantes solars.</p>';
  };
  drawProjects(projects);
  $("#pchips").addEventListener("click", (event) => {
    const chip = event.target.closest(".chip");
    if (!chip) return;
    main.querySelectorAll("#pchips .chip").forEach((el) => el.setAttribute("aria-pressed", String(el === chip)));
    drawProjects(groups[chip.dataset.g]);
  });

  $("#follow").addEventListener("click", () => $("#dlg").showModal());
  $("#dlg").addEventListener("close", async () => {
    const action = $("#dlg").returnValue;
    try {
      if (action === "save") {
        const form = Object.fromEntries(new FormData($("#favform")));
        await api.put(`/me/favorites/${code}`, { note: form.note, alert_metric: form.alert_metric || null,
          alert_threshold: form.alert_metric ? Number(form.alert_threshold) : null });
        toast("Desat a Les meves comarques");
      } else if (action === "remove") {
        await api.del(`/me/favorites/${code}`);
        toast("Ja no segueixes aquesta comarca");
      } else return;
      county(main, code);
    } catch (error) { showError(error); }
  });
}

// -------------------------------------------------------------- favorites
const METRIC = { opportunity_all: "oportunitat global", opportunity_solar: "oportunitat solar", opportunity_wind: "oportunitat eòlica", opportunity_hydro: "oportunitat hidro" };

export async function favorites(main) {
  const data = await api.get("/me/favorites");
  main.innerHTML = `<header class="page-head"><div><h1>Les meves comarques</h1>
    <p class="lede">Les comarques que segueixes. L'alerta salta quan la puntuació triada (darrers 365 dies) arriba al teu llindar.</p></div></header>
    <div class="card">${data.items.length ? `<div class="table-wrap"><table><thead><tr><th>Comarca</th><th>Nota</th><th>Alerta</th><th class="num">Ara</th><th>Estat</th><th></th></tr></thead><tbody>${data.items.map((f) => `<tr>
      <td><a class="name" href="#/county/${f.county_code}">${esc(f.county_name)}</a></td><td>${esc(f.note) || '<span class="muted">–</span>'}</td>
      <td>${f.alert_metric ? `${esc(METRIC[f.alert_metric] || f.alert_metric)} ≥ ${fmt(f.alert_threshold)}` : '<span class="muted">sense alerta</span>'}</td>
      <td class="num"><b>${fmt(f.current_value)}</b></td>
      <td>${f.alert_metric ? (f.alert_triggered ? '<span class="badge good">Activada</span>' : '<span class="badge">En espera</span>') : ""}</td>
      <td class="num"><button class="link" data-del="${f.county_code}">Treu</button></td></tr>`).join("")}</tbody></table></div>`
    : `<div class="empty"><div class="flag-band" aria-hidden="true">${"<i></i>".repeat(9)}</div><h2>Encara no segueixes cap comarca</h2>
      <p class="muted">Obre'n una des de l'atles o des del rànquing i prem «Segueix aquesta comarca». Podràs posar-hi una nota i una alerta.</p>
      <a href="#/map"><button class="primary">Ves a l'atles${icon("arrow", 16)}</button></a></div>`}</div>`;
  main.addEventListener("click", async (e) => {
    if (!e.target.dataset.del) return;
    await api.del(`/me/favorites/${e.target.dataset.del}`);
    favorites(main);
  }, { once: true });
}

// ---------------------------------------------------------------- profile
export async function profile(main) {
  const me = await api.get(`/users/${session.get().userId}`);
  main.innerHTML = `<header class="page-head"><div><h1>El meu perfil</h1>
    <p class="lede">Membre des del ${new Date(me.created_at).toLocaleDateString("ca-ES")} · rol: ${me.role === "admin" ? "administrador" : "usuari"}</p></div></header>
    <div class="card" style="max-width:520px"><form id="f" class="stack">
    <label>Nom complet <input name="full_name" value="${esc(me.full_name)}" maxlength="120"></label>
    <label>Correu electrònic <input name="email" type="email" value="${esc(me.email)}" required></label>
    <details><summary class="muted">Canvia la contrasenya</summary><div class="stack" style="margin-top:12px">
      <label>Contrasenya actual <input name="current_password" type="password" autocomplete="current-password"></label>
      <label>Contrasenya nova <input name="password" type="password" minlength="8" autocomplete="new-password"></label></div></details>
    <div id="err"></div><div><button class="primary">Desa els canvis</button></div></form>
    <hr><button id="delete" class="danger">Esborra el meu compte</button></div>`;
  $("#f").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.target));
    const body = { full_name: form.full_name, email: form.email };
    if (form.password) Object.assign(body, { password: form.password, current_password: form.current_password });
    try { await api.put(`/users/${me.id}`, body); toast("Perfil actualitzat"); } catch (error) { showError(error, $("#err")); }
  });
  $("#delete").addEventListener("click", async () => {
    if (!confirm("Vols esborrar el teu compte? Es tancarà la sessió.")) return;
    await api.del(`/users/${me.id}`);
    session.clear();
    location.hash = "#/login";
  });
}
