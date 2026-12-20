// Views for every registered user: ranking, pipeline, county page, favourites, profile (the map lives in map.js).
import { api, session } from "../api.js";
import { icon } from "../icons.js";
import { createScene } from "../scene.js";
import {
  $, SERIES, TECH_COLOUR, TECH_NAME, chart, esc, fmt, pager, qualityBox, scoreBar, showError, toast,
} from "../ui.js";

const TECH_LABEL = TECH_NAME;

// Interpretació de la correlació de Pearson (l'API la dóna en anglès).
function corrText(r) {
  if (r === null || r === undefined) return "No hi ha prou dades per calcular-la.";
  const a = Math.abs(r);
  if (a < 0.2) return "Cap relació clara: les instal·lacions no es posen on hi ha més recurs.";
  const kind = a < 0.5 ? "feble" : a < 0.8 ? "moderada" : "forta";
  return r > 0 ? `Relació ${kind}: es construeix més on el recurs és millor.` : `Relació ${kind} inversa: es construeix més on el recurs és pitjor.`;
}
const state = { technology: "all", layer: "opportunity", dateFrom: "", dateTo: "" };

function periodQuery() {
  return { date_from: state.dateFrom || undefined, date_to: state.dateTo || undefined };
}

function periodInputs() {
  return `<label>Des de <input type="date" name="date_from" value="${state.dateFrom}"></label>
          <label>Fins a <input type="date" name="date_to" value="${state.dateTo}"></label>`;
}

function bindFilters(root, onChange) {
  root.querySelectorAll(".filters select, .filters input").forEach((el) => el.addEventListener("change", () => {
    const key = { date_from: "dateFrom", date_to: "dateTo" }[el.name] || el.name;
    state[key] = el.value;
    onChange();
  }));
}

// ---------------------------------------------------------------- ranking
export async function ranking(main) {
  const tech = state.technology === "all" ? "solar" : state.technology;
  main.innerHTML = `<h1>Rànquing: recurs natural i què hi ha construït</h1>
    <div class="filters"><label>Tecnologia <select name="technology">${["solar", "wind", "hydro"].map((k) =>
      `<option value="${k}" ${tech === k ? "selected" : ""}>${TECH_LABEL[k]}</option>`).join("")}</select></label>
      ${periodInputs()}</div>
    <div class="grid two">
      <div class="card"><h2>Recurs i saturació per comarca</h2>
        <p class="muted small">Tots dos en la mateixa escala de 0 a 1. L'oportunitat és alta on la barra blava és alta i la línia ambre és baixa.</p>
        <div class="chart-box tall"><canvas id="overlay"></canvas></div></div>
      <div class="card"><h2>La potència instal·lada segueix el recurs?</h2><p id="corr" class="small"></p>
        <div class="chart-box tall"><canvas id="scatter"></canvas></div></div>
    </div>
    <div class="card" style="margin-top:16px"><h2>Taula</h2><div class="table-wrap" id="table"></div></div>
    <div id="quality" style="margin-top:16px"></div>`;
  state.technology = tech;
  bindFilters(main, () => ranking(main));

  const data = await api.get("/analytics/potential-vs-installed", { technology: tech, ...periodQuery() });
  const items = data.items.filter((i) => i.potential !== null).sort((a, b) => b.opportunity - a.opportunity);
  chart($("#overlay"), {
    data: {
      labels: items.map((i) => i.name),
      datasets: [
        { type: "bar", label: "Recurs", data: items.map((i) => i.potential), backgroundColor: SERIES[0], order: 2 },
        { type: "line", label: "Saturació", data: items.map((i) => i.saturation), borderColor: SERIES[1],
          backgroundColor: SERIES[1], pointRadius: 3, order: 1 },
      ],
    },
    options: { scales: { y: { min: 0, max: 1, title: { display: true, text: "puntuació (0-1)" } },
      x: { ticks: { autoSkip: false, maxRotation: 70, font: { size: 10 } } } } },
  });
  chart($("#scatter"), {
    type: "scatter",
    data: { datasets: [{ label: "Comarca", data: data.items.filter((i) => i.potential !== null)
      .map((i) => ({ x: i.potential, y: i.density_mw_km2, name: i.name })),
    backgroundColor: SERIES[0], pointRadius: 5, pointHoverRadius: 8, borderColor: "#fff", borderWidth: 2 }] },
    options: {
      plugins: { legend: { display: false }, tooltip: { mode: "nearest", intersect: true,
        callbacks: { label: (c) => `${c.raw.name}: recurs ${fmt(c.raw.x)}, ${fmt(c.raw.y, 4)} MW/km²` } } },
      scales: { x: { min: 0, max: 1, title: { display: true, text: "recurs (0-1, Open-Meteo)" } },
        y: { title: { display: true, text: "MW instal·lats per km² (ICAEN)" } } },
    },
  });
  $("#corr").innerHTML = `<b>r de Pearson = ${fmt(data.correlation.pearson_r, 3)}</b> sobre ${data.correlation.counties} comarques. ${esc(corrText(data.correlation.pearson_r))}`;
  $("#table").innerHTML = `<table><thead><tr><th>Comarca</th><th class="num">Recurs</th><th class="num">MW instal·lats</th>
    <th class="num">MW/km²</th><th class="num">Saturació</th><th class="num">Oportunitat</th></tr></thead><tbody>
    ${data.items.slice().sort((a, b) => (b.opportunity ?? -1) - (a.opportunity ?? -1)).map((i) => `<tr class="clickable" data-code="${i.code}">
      <td>${esc(i.name)}</td><td class="num">${fmt(i.potential)}</td><td class="num">${fmt(i.installed_mw, 1)}</td>
      <td class="num">${fmt(i.density_mw_km2, 4)}</td><td class="num">${fmt(i.saturation)}</td>
      <td class="num">${scoreBar(i.opportunity)}</td></tr>`).join("")}</tbody></table>`;
  $("#table").addEventListener("click", (e) => {
    const row = e.target.closest("tr[data-code]");
    if (row) location.hash = `#/county/${row.dataset.code}`;
  });
  $("#quality").innerHTML = qualityBox(data.data_quality);
}

// --------------------------------------------------------------- pipeline
export async function pipeline(main) {
  const tech = ["solar", "wind"].includes(state.pipelineTech) ? state.pipelineTech : "wind";
  main.innerHTML = `<h1>Projectes en tràmit i recurs natural</h1>
    <p class="muted">Parcs eòlics i plantes solars encara en tràmit o autoritzats (ICAEN), comparats amb el recurs natural de la comarca (Open-Meteo).</p>
    <div class="filters"><label>Tecnologia <select name="pipelineTech">
      <option value="wind" ${tech === "wind" ? "selected" : ""}>Parcs eòlics</option>
      <option value="solar" ${tech === "solar" ? "selected" : ""}>Plantes solars</option></select></label>${periodInputs()}</div>
    <div class="grid kpis" id="kpis"></div>
    <div class="grid two" style="margin-top:16px">
      <div class="card"><h2>MW en tràmit per comarca</h2><div class="chart-box tall"><canvas id="bars"></canvas></div></div>
      <div class="card"><h2>Veredictes</h2><div class="table-wrap" id="table"></div></div>
    </div><div id="quality" style="margin-top:16px"></div>`;
  bindFilters(main, () => pipeline(main));
  const data = await api.get("/analytics/pipeline", { technology: tech, ...periodQuery() });
  const withPipe = data.items.filter((i) => i.pipeline_mw > 0);
  const verdictLabel = { well_placed: ["good", "Ben situat"], untapped: ["warn", "Sense aprofitar"],
    weak_resource: ["bad", "Recurs feble"], none: ["", "Res previst"], unknown: ["", "Sense dades de clima"] };
  $("#kpis").innerHTML = `
    <div class="card kpi"><div class="label">MW en tràmit</div><div class="value">${fmt(data.summary.pipeline_mw, 0)}</div></div>
    <div class="card kpi"><div class="label">Recurs ponderat per MW</div><div class="value">${fmt(data.summary.mw_weighted_potential)}</div>
      <div class="sub">1 = tots els MW a la millor comarca</div></div>
    <div class="card kpi"><div class="label">r de Pearson (recurs i projectes)</div><div class="value">${fmt(data.summary.pearson_r_potential_vs_pipeline)}</div>
      <div class="sub">${esc(corrText(data.summary.pearson_r_potential_vs_pipeline))}</div></div>`;
  chart($("#bars"), {
    type: "bar",
    data: { labels: withPipe.map((i) => i.name),
      datasets: [{ label: "MW en tràmit", data: withPipe.map((i) => i.pipeline_mw), backgroundColor: SERIES[0] }] },
    options: { indexAxis: "y", plugins: { legend: { display: false } },
      scales: { x: { title: { display: true, text: "MW en tràmit o autoritzats" } } } },
  });
  $("#table").innerHTML = `<table><thead><tr><th>Comarca</th><th class="num">Recurs</th><th class="num">MW en tràmit</th>
    <th class="num">MW instal·lats</th><th>Veredicte</th></tr></thead><tbody>${data.items.map((i) => {
      const [cls, label] = verdictLabel[i.verdict];
      return `<tr class="clickable" data-code="${i.code}"><td>${esc(i.name)}</td><td class="num">${fmt(i.potential)}</td>
        <td class="num">${fmt(i.pipeline_mw, 1)}</td><td class="num">${fmt(i.installed_mw, 1)}</td>
        <td><span class="badge ${cls}">${label}</span></td></tr>`;
    }).join("")}</tbody></table>`;
  $("#table").addEventListener("click", (e) => {
    const row = e.target.closest("tr[data-code]");
    if (row) location.hash = `#/county/${row.dataset.code}`;
  });
  $("#quality").innerHTML = qualityBox(data.data_quality);
}

// ----------------------------------------------------------------- county
let geojsonPromise;

// A small diorama on top of the county page: the county stands out on a low, flat Catalonia.
async function heroScene(main, code, profile) {
  geojsonPromise ??= fetch("/data/comarques.geojson").then((r) => r.json());
  const geojson = await geojsonPromise;
  const host = main.querySelector("#hero");
  if (!host) return;
  const scene = createScene(host, geojson, { interactive: false, ambient: true });
  const best = ["solar", "wind", "hydro"].reduce((a, t) => ((profile.opportunity[t] ?? -1) > (profile.opportunity[a] ?? -1) ? t : a), "solar");
  const values = {};
  geojson.features.forEach((f) => { values[f.properties.code] = f.properties.code === code ? 0.42 : 0.05; });
  scene.setValues(values, { tech: "all", glyphs: { [code]: best } });
  scene.setTimeOfDay("noon");
  scene.fit(false, 0, 1);
  setTimeout(() => scene.flyToCounty(code, 0.95), 250);
  const previous = main.cleanup;
  main.cleanup = () => { previous?.(); scene.destroy(); };
}

function lineChart(canvas, series, key, label, color) {
  chart(canvas, {
    type: "line",
    data: { labels: series.map((p) => p.period_start),
      datasets: [{ label, data: series.map((p) => p[key]), borderColor: color, backgroundColor: color,
        segment: { borderDash: (ctx) => (series[ctx.p1DataIndex]?.is_forecast ? [6, 4] : undefined) } }] },
    options: { plugins: { legend: { display: false } }, scales: { y: { title: { display: true, text: label } } } },
  });
}

export async function county(main, code) {
  const [profile, weather, favorites] = await Promise.all([
    api.get(`/analytics/counties/${code}/profile`, periodQuery()),
    api.get(`/analytics/counties/${code}/weather`, { granularity: "month", include_forecast: true, ...periodQuery() }),
    api.get("/me/favorites"),
  ]);
  const fav = favorites.items.find((f) => f.county_code === code);
  const c = profile.county;
  const kpi = (t) => `<div class="card kpi"><div class="label">${TECH_LABEL[t]}</div>
    <div class="value">${fmt(profile.opportunity[t])}</div>
    <div class="sub">oportunitat · lloc ${profile.rank[t] ?? "–"}/43<br>recurs ${fmt(profile.potential[t])} ·
      saturació ${fmt(profile.saturation[t])}<br>${fmt(profile.installed_mw[t], 1)} MW instal·lats</div></div>`;
  main.innerHTML = `<section class="county-head"><div class="county-hero" id="hero" aria-hidden="true"></div>
      <div class="county-title"><a class="back" href="#/map">${icon("map", 16)}Torna a l'atles</a><h1>${esc(c.name)}</h1>
      <p class="muted">Capital: ${esc(c.capital)} · ${fmt(c.area_km2, 0)} km² · lloc global ${profile.rank.all ?? "–"} de 43</p>
      <button id="follow" class="${fav ? "ghost" : "primary"}">${icon("star", 16)}${fav ? "Ho segueixes" : "Segueix aquesta comarca"}</button></div></section>
    <div class="grid kpis">${["solar", "wind", "hydro"].map(kpi).join("")}
      <div class="card kpi"><div class="label">Recurs (mitjana del període)</div>
      <div class="sub" style="font-size:.88rem;line-height:1.6">${icon("sun", 15)} ${fmt(profile.resource.radiation_mj_m2_day)} MJ/m²/dia<br>
      ${icon("wind", 15)} ${fmt(profile.resource.wind_power_density_w_m2)} W/m² (${fmt(profile.resource.wind_mean_kmh)} km/h)<br>
      ${icon("drop", 15)} ${fmt(profile.resource.river_discharge_m3s)} m³/s al riu principal<br>
      Pluja ${fmt(profile.resource.precipitation_mm_year, 0)} mm/any · neu ${fmt(profile.resource.snowfall_cm_year, 0)} cm/any</div></div>
    </div>
    <h2 style="margin-top:20px">Història del clima (mensual; discontínua = previsió)</h2>
    <div class="grid three">
      <div class="card"><h3>Radiació solar (MJ/m²/dia)</h3><div class="chart-box small"><canvas id="c-rad"></canvas></div></div>
      <div class="card"><h3>Velocitat mitjana del vent (km/h)</h3><div class="chart-box small"><canvas id="c-wind"></canvas></div></div>
      <div class="card"><h3>Cabal del riu principal (m³/s)</h3><div class="chart-box small"><canvas id="c-river"></canvas></div></div>
    </div>
    <h2 style="margin-top:20px">Potència instal·lada al llarg del temps (ICAEN)</h2>
    <div class="grid two">
      <div class="card"><h3>Nou solar d'autoconsum per any (MW)</h3><div class="chart-box small"><canvas id="c-self"></canvas></div></div>
      <div class="card"><h3>Registre de producció (MW, acaba el 2023)</h3><div class="chart-box small"><canvas id="c-reg"></canvas></div></div>
    </div>
    <div class="card" style="margin-top:16px"><h2>Parcs eòlics i plantes solars (${profile.projects.length})</h2><div class="table-wrap" id="projects"></div></div>
    <div id="quality" style="margin-top:16px"></div>
    <dialog id="dlg"><form method="dialog" id="favform"><h2>Segueix ${esc(c.name)}</h2>
      <label>Nota <input name="note" maxlength="280" value="${esc(fav?.note || "")}"></label>
      <label>Avisa'm quan <select name="alert_metric"><option value="">sense alerta</option>
        ${Object.entries({ opportunity_all: "l'oportunitat global", opportunity_solar: "l'oportunitat solar", opportunity_wind: "l'oportunitat eòlica", opportunity_hydro: "l'oportunitat hidro" }).map(([m, label]) =>
          `<option value="${m}" ${fav?.alert_metric === m ? "selected" : ""}>${label}</option>`).join("")}</select></label>
      <label>arribi almenys a <input name="alert_threshold" type="number" min="0" max="1" step="0.05" value="${fav?.alert_threshold ?? 0.5}"></label>
      <div class="row"><button class="primary" value="save">Desa</button>${fav ? '<button value="remove" class="danger">Deixa de seguir</button>' : ""}
      <button value="cancel">Cancel·la</button></div></form></dialog>`;

  heroScene(main, code, profile);

  const series = weather.series;
  lineChart($("#c-rad"), series, "radiation_mj_m2", "MJ/m²/dia", SERIES[0]);
  lineChart($("#c-wind"), series, "wind_mean_kmh", "km/h", SERIES[0]);
  lineChart($("#c-river"), series, "river_discharge_m3s", "m³/s", SERIES[0]);
  const self = (profile.capacity_trend["self_consumption:solar"] || []).filter((p) => p.year);
  chart($("#c-self"), { type: "bar", data: { labels: self.map((p) => p.year),
    datasets: [{ label: "MW", data: self.map((p) => p.capacity_mw), backgroundColor: SERIES[0] }] },
  options: { plugins: { legend: { display: false } } } });
  const regTechs = ["solar", "wind", "hydro"].filter((t) => profile.capacity_trend[`production_register:${t}`]);
  const years = [...new Set(regTechs.flatMap((t) => profile.capacity_trend[`production_register:${t}`].map((p) => p.year)))].sort();
  chart($("#c-reg"), { type: "line", data: { labels: years, datasets: regTechs.map((t) => {
    const points = Object.fromEntries(profile.capacity_trend[`production_register:${t}`].map((p) => [p.year, p.capacity_mw]));
    return { label: TECH_LABEL[t], data: years.map((y) => points[y] ?? null), borderColor: TECH_COLOUR[t], backgroundColor: TECH_COLOUR[t] };
  }) } });

  $("#projects").innerHTML = profile.projects.length ? `<table><thead><tr><th>Nom</th><th>Tipus</th><th>Municipi</th>
    <th class="num">MW aquí</th><th>Estat</th><th>Titular</th></tr></thead><tbody>${profile.projects.map((p) => `<tr>
      <td>${esc(p.name)}</td><td>${esc(p.technology)}</td><td>${esc(p.municipality)}</td><td class="num">${fmt(p.capacity_mw, 2)}</td>
      <td><span class="badge ${p.status === "in_service" ? "good" : p.status === "rejected" ? "bad" : "warn"}">${esc(p.status_raw)}</span></td>
      <td class="small">${esc(p.holder)}</td></tr>`).join("")}</tbody></table>` : '<p class="muted">No hi consten parcs eòlics ni plantes solars.</p>';
  $("#quality").innerHTML = qualityBox(profile.data_quality);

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
export async function favorites(main) {
  const data = await api.get("/me/favorites");
  main.innerHTML = `<h1>Les meves comarques</h1><p class="muted">Les comarques que segueixes. L'alerta salta quan la puntuació triada
    (darrers 365 dies) arriba al teu llindar.</p>
    <div class="card">${data.items.length ? `<table><thead><tr><th>Comarca</th><th>Nota</th><th>Alerta</th>
      <th class="num">Ara</th><th>Estat</th><th></th></tr></thead><tbody>${data.items.map((f) => `<tr>
      <td><a href="#/county/${f.county_code}">${esc(f.county_name)}</a></td><td>${esc(f.note)}</td>
      <td>${f.alert_metric ? `${esc(f.alert_metric)} ≥ ${fmt(f.alert_threshold)}` : "–"}</td>
      <td class="num">${fmt(f.current_value)}</td>
      <td>${f.alert_metric ? (f.alert_triggered ? '<span class="badge good">Activada</span>' : '<span class="badge">En espera</span>') : ""}</td>
      <td><button class="link" data-del="${f.county_code}">Treu</button></td></tr>`).join("")}</tbody></table>`
      : `<p>Encara no segueixes cap comarca. Obre'n una des de l'<a href="#/map">atles</a> i prem «Segueix aquesta comarca».</p>`}</div>`;
  main.addEventListener("click", async (e) => {
    if (!e.target.dataset.del) return;
    await api.del(`/me/favorites/${e.target.dataset.del}`);
    favorites(main);
  }, { once: true });
}

// ---------------------------------------------------------------- profile
export async function profile(main) {
  const me = await api.get(`/users/${session.get().userId}`);
  main.innerHTML = `<div class="auth card" style="max-width:480px"><h1>El meu perfil</h1>
    <p class="muted small">Membre des del ${new Date(me.created_at).toLocaleDateString("ca-ES")} · rol: ${me.role === "admin" ? "administrador" : "usuari"}</p>
    <form id="f"><label>Nom complet <input name="full_name" value="${esc(me.full_name)}" maxlength="120"></label>
    <label>Correu electrònic <input name="email" type="email" value="${esc(me.email)}" required></label>
    <details><summary>Canvia la contrasenya</summary><div class="stack" style="margin-top:8px">
      <label>Contrasenya actual <input name="current_password" type="password" autocomplete="current-password"></label>
      <label>Contrasenya nova <input name="password" type="password" minlength="8" autocomplete="new-password"></label></div></details>
    <div id="err"></div><button class="primary">Desa els canvis</button></form>
    <hr style="margin:20px 0;border:none;border-top:1px solid var(--mist)">
    <button id="delete" class="danger">Esborra el meu compte</button></div>`;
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
