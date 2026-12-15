// Views for every registered user: auth, map, ranking, pipeline, county page, favourites, profile.
import { api, session } from "../api.js";
import {
  $, NO_DATA, RAMP, SERIES, chart, esc, fmt, pager, qualityBox, rampColor, scoreBar, showError, toast,
} from "../ui.js";

const TECH_LABEL = { all: "All technologies", solar: "Solar", wind: "Wind", hydro: "Hydro" };
const state = { technology: "all", layer: "opportunity", dateFrom: "", dateTo: "" };

function periodQuery() {
  return { date_from: state.dateFrom || undefined, date_to: state.dateTo || undefined };
}

function periodInputs() {
  return `<label>From <input type="date" name="date_from" value="${state.dateFrom}"></label>
          <label>To <input type="date" name="date_to" value="${state.dateTo}"></label>`;
}

function bindFilters(root, onChange) {
  root.querySelectorAll(".filters select, .filters input").forEach((el) => el.addEventListener("change", () => {
    const key = { date_from: "dateFrom", date_to: "dateTo" }[el.name] || el.name;
    state[key] = el.value;
    onChange();
  }));
}

// ------------------------------------------------------------------- auth
export async function login(main) {
  main.innerHTML = `<div class="auth card"><h1>Log in</h1><p class="muted">Where is it worth building renewables in Catalonia?</p>
    <form id="f"><label>E-mail <input name="email" type="email" required autocomplete="username"></label>
    <label>Password <input name="password" type="password" required autocomplete="current-password"></label>
    <div id="err"></div><button class="primary">Log in</button>
    <p class="small">No account? <a href="#/register">Register</a></p></form></div>`;
  $("#f").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.target));
    try {
      session.set(await api.post("/auth/login", form, { auth: false }));
      location.hash = "#/map";
    } catch (error) { showError(error, $("#err")); }
  });
}

export async function register(main) {
  main.innerHTML = `<div class="auth card"><h1>Create an account</h1>
    <form id="f"><label>Full name <input name="full_name" maxlength="120"></label>
    <label>E-mail <input name="email" type="email" required></label>
    <label>Password (8+ characters, letters and digits) <input name="password" type="password" minlength="8" required autocomplete="new-password"></label>
    <div id="err"></div><button class="primary">Register</button>
    <p class="small">Already registered? <a href="#/login">Log in</a></p></form></div>`;
  $("#f").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.target));
    try {
      await api.post("/auth/register", form, { auth: false });
      session.set(await api.post("/auth/login", { email: form.email, password: form.password }, { auth: false }));
      toast("Welcome to WattPerWeather!");
      location.hash = "#/map";
    } catch (error) {
      const fields = error.details?.map((d) => `${d.field}: ${d.message}`).join("; ");
      showError(fields ? { message: fields } : error, $("#err"));
    }
  });
}

// -------------------------------------------------------------------- map
let geojson;

export async function mapView(main) {
  if (state.layer !== "opportunity" && state.technology === "all") state.technology = "solar";
  main.innerHTML = `<h1>Opportunity map</h1>
    <p class="muted">Opportunity = natural potential × (1 − saturation). Dark = good resource and little built yet.</p>
    <div class="filters">
      <label>Technology <select name="technology">${Object.entries(TECH_LABEL).map(([k, v]) =>
        `<option value="${k}" ${state.technology === k ? "selected" : ""}>${v}</option>`).join("")}</select></label>
      <label>Layer <select name="layer">${["opportunity", "potential", "saturation"].map((k) =>
        `<option ${state.layer === k ? "selected" : ""}>${k}</option>`).join("")}</select></label>
      ${periodInputs()}
    </div>
    <div class="map-layout"><div id="map"></div><div class="stack" id="side"></div></div>
    <div id="quality" style="margin-top:16px"></div>`;
  bindFilters(main, () => mapView(main));

  geojson ??= await fetch("/data/comarques.geojson").then((r) => r.json());
  const [ranking, summary] = await Promise.all([
    api.get("/analytics/opportunity-ranking", { technology: state.technology, limit: 100, ...periodQuery() }),
    api.get("/analytics/summary", periodQuery()),
  ]);
  const byCode = Object.fromEntries(ranking.items.map((i) => [i.code, i]));
  const tech = state.technology === "all" ? "solar" : state.technology;
  const valueOf = (item) => {
    if (!item) return null;
    if (state.layer === "opportunity") return item.score;
    return item[state.layer]?.[tech] ?? null;
  };

  const map = L.map("map", { zoomSnap: 0.25 }).setView([41.75, 1.6], 8);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 12, attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);
  const layer = L.geoJSON(geojson, {
    style: (f) => ({ fillColor: rampColor(valueOf(byCode[f.properties.code])), fillOpacity: 0.85,
      color: "#ffffff", weight: 1.5 }),
    onEachFeature: (f, l) => {
      const item = byCode[f.properties.code];
      const label = state.layer === "opportunity" ? `${TECH_LABEL[state.technology]} opportunity` : `${tech} ${state.layer}`;
      l.bindTooltip(`<b>${esc(f.properties.name)}</b><br>${label}: ${fmt(valueOf(item), 2)}${item ? `<br>Rank ${item.rank}` : ""}`,
        { sticky: true });
      l.on("mouseover", () => l.setStyle({ weight: 3, color: "#191919" }));
      l.on("mouseout", () => l.setStyle({ weight: 1.5, color: "#ffffff" }));
      l.on("click", () => { location.hash = `#/county/${f.properties.code}`; });
    },
  }).addTo(map);
  map.fitBounds(layer.getBounds(), { padding: [10, 10] });

  const legend = L.control({ position: "bottomleft" });
  legend.onAdd = () => {
    const div = L.DomUtil.create("div", "legend");
    div.innerHTML = `<b>${esc(state.layer)}</b> (${esc(state.layer === "opportunity" ? TECH_LABEL[state.technology] : tech)})
      <div class="ramp">${RAMP.map((c) => `<span style="background:${c}"></span>`).join("")}</div>
      <div class="ends"><span>0 low</span><span>1 high</span></div>
      <div><span style="display:inline-block;width:10px;height:10px;background:${NO_DATA}"></span> no data</div>`;
    return div;
  };
  legend.addTo(map);

  const top = ranking.items.slice(0, 10).map((i) => `<tr class="clickable" data-code="${i.code}">
      <td>${i.rank}</td><td>${esc(i.name)}</td><td class="num">${scoreBar(i.score)}</td></tr>`).join("");
  const techCards = ["solar", "wind", "hydro"].map((t) => {
    const s = summary.technologies[t];
    return `<div class="card kpi"><div class="label">${TECH_LABEL[t]} installed</div>
      <div class="value">${fmt(s.installed_mw, 0)} MW</div>
      <div class="sub">Best: ${esc(s.best_opportunities[0]?.name || "–")} · Most crowded: ${esc(s.most_crowded[0]?.name || "–")}</div></div>`;
  }).join("");
  $("#side").innerHTML = `<div class="card"><h2>Top 10 – ${esc(TECH_LABEL[state.technology])}</h2>
      <table><thead><tr><th>#</th><th>County</th><th class="num">Opportunity</th></tr></thead><tbody>${top}</tbody></table></div>
      <div class="grid">${techCards}</div>`;
  $("#side").addEventListener("click", (e) => {
    const row = e.target.closest("tr[data-code]");
    if (row) location.hash = `#/county/${row.dataset.code}`;
  });
  $("#quality").innerHTML = qualityBox(ranking.data_quality);
}

// ---------------------------------------------------------------- ranking
export async function ranking(main) {
  const tech = state.technology === "all" ? "solar" : state.technology;
  main.innerHTML = `<h1>Ranking and potential vs installed</h1>
    <div class="filters"><label>Technology <select name="technology">${["solar", "wind", "hydro"].map((k) =>
      `<option value="${k}" ${tech === k ? "selected" : ""}>${TECH_LABEL[k]}</option>`).join("")}</select></label>
      ${periodInputs()}</div>
    <div class="grid two">
      <div class="card"><h2>Potential and saturation by county</h2>
        <p class="muted small">Both on the same 0-1 scale. Opportunity is high where the blue bar is tall and the orange line is low.</p>
        <div class="chart-box tall"><canvas id="overlay"></canvas></div></div>
      <div class="card"><h2>Does capacity follow the resource?</h2><p id="corr" class="small"></p>
        <div class="chart-box tall"><canvas id="scatter"></canvas></div></div>
    </div>
    <div class="card" style="margin-top:16px"><h2>Table</h2><div class="table-wrap" id="table"></div></div>
    <div id="quality" style="margin-top:16px"></div>`;
  state.technology = tech;
  bindFilters(main, () => ranking(main));

  const data = await api.get("/analytics/potential-vs-installed", { technology: tech, ...periodQuery() });
  const items = data.items.filter((i) => i.potential !== null).sort((a, b) => b.opportunity - a.opportunity);
  chart($("#overlay"), {
    data: {
      labels: items.map((i) => i.name),
      datasets: [
        { type: "bar", label: "Potential", data: items.map((i) => i.potential), backgroundColor: SERIES[0], order: 2 },
        { type: "line", label: "Saturation", data: items.map((i) => i.saturation), borderColor: SERIES[1],
          backgroundColor: SERIES[1], pointRadius: 3, order: 1 },
      ],
    },
    options: { scales: { y: { min: 0, max: 1, title: { display: true, text: "score (0-1)" } },
      x: { ticks: { autoSkip: false, maxRotation: 70, font: { size: 10 } } } } },
  });
  chart($("#scatter"), {
    type: "scatter",
    data: { datasets: [{ label: "County", data: data.items.filter((i) => i.potential !== null)
      .map((i) => ({ x: i.potential, y: i.density_mw_km2, name: i.name })),
    backgroundColor: SERIES[0], pointRadius: 5, pointHoverRadius: 8, borderColor: "#fff", borderWidth: 2 }] },
    options: {
      plugins: { legend: { display: false }, tooltip: { mode: "nearest", intersect: true,
        callbacks: { label: (c) => `${c.raw.name}: potential ${fmt(c.raw.x)}, ${fmt(c.raw.y, 4)} MW/km²` } } },
      scales: { x: { min: 0, max: 1, title: { display: true, text: "potential (0-1, Open-Meteo)" } },
        y: { title: { display: true, text: "installed MW per km² (ICAEN)" } } },
    },
  });
  $("#corr").innerHTML = `<b>Pearson r = ${fmt(data.correlation.pearson_r, 3)}</b> over ${data.correlation.counties} counties. ${esc(data.correlation.interpretation)}`;
  $("#table").innerHTML = `<table><thead><tr><th>County</th><th class="num">Potential</th><th class="num">Installed MW</th>
    <th class="num">MW/km²</th><th class="num">Saturation</th><th class="num">Opportunity</th></tr></thead><tbody>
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
  main.innerHTML = `<h1>Projects in process vs potential</h1>
    <p class="muted">Wind farms and solar plants still in process or authorised (ICAEN), against the county's natural potential (Open-Meteo).</p>
    <div class="filters"><label>Technology <select name="pipelineTech">
      <option value="wind" ${tech === "wind" ? "selected" : ""}>Wind farms</option>
      <option value="solar" ${tech === "solar" ? "selected" : ""}>Solar plants</option></select></label>${periodInputs()}</div>
    <div class="grid kpis" id="kpis"></div>
    <div class="grid two" style="margin-top:16px">
      <div class="card"><h2>Pipeline MW by county</h2><div class="chart-box tall"><canvas id="bars"></canvas></div></div>
      <div class="card"><h2>Verdicts</h2><div class="table-wrap" id="table"></div></div>
    </div><div id="quality" style="margin-top:16px"></div>`;
  bindFilters(main, () => pipeline(main));
  const data = await api.get("/analytics/pipeline", { technology: tech, ...periodQuery() });
  const withPipe = data.items.filter((i) => i.pipeline_mw > 0);
  const verdictLabel = { well_placed: ["good", "Well placed"], untapped: ["warn", "Untapped"],
    weak_resource: ["bad", "Weak resource"], none: ["", "Nothing planned"], unknown: ["", "No weather data"] };
  $("#kpis").innerHTML = `
    <div class="card kpi"><div class="label">MW in the pipeline</div><div class="value">${fmt(data.summary.pipeline_mw, 0)}</div></div>
    <div class="card kpi"><div class="label">MW-weighted potential</div><div class="value">${fmt(data.summary.mw_weighted_potential)}</div>
      <div class="sub">1 = all MW in the best county</div></div>
    <div class="card kpi"><div class="label">Pearson r (potential vs pipeline)</div><div class="value">${fmt(data.summary.pearson_r_potential_vs_pipeline)}</div>
      <div class="sub">${esc(data.summary.interpretation)}</div></div>`;
  chart($("#bars"), {
    type: "bar",
    data: { labels: withPipe.map((i) => i.name),
      datasets: [{ label: "Pipeline MW", data: withPipe.map((i) => i.pipeline_mw), backgroundColor: SERIES[0] }] },
    options: { indexAxis: "y", plugins: { legend: { display: false } },
      scales: { x: { title: { display: true, text: "MW in process or authorised" } } } },
  });
  $("#table").innerHTML = `<table><thead><tr><th>County</th><th class="num">Potential</th><th class="num">Pipeline MW</th>
    <th class="num">Installed MW</th><th>Verdict</th></tr></thead><tbody>${data.items.map((i) => {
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
    <div class="sub">opportunity · rank ${profile.rank[t] ?? "–"}/43<br>potential ${fmt(profile.potential[t])} ·
      saturation ${fmt(profile.saturation[t])}<br>${fmt(profile.installed_mw[t], 1)} MW installed</div></div>`;
  main.innerHTML = `<div class="row spread"><div><h1>${esc(c.name)}</h1>
      <p class="muted">Capital ${esc(c.capital)} · ${fmt(c.area_km2, 0)} km² · overall rank ${profile.rank.all ?? "–"} of 43</p></div>
      <button id="follow" class="${fav ? "" : "primary"}">${fav ? "★ Following" : "☆ Follow this county"}</button></div>
    <div class="grid kpis">${["solar", "wind", "hydro"].map(kpi).join("")}
      <div class="card kpi"><div class="label">Resource (period mean)</div>
      <div class="sub" style="font-size:.88rem;line-height:1.6">☀ ${fmt(profile.resource.radiation_mj_m2_day)} MJ/m²/day<br>
      💨 ${fmt(profile.resource.wind_power_density_w_m2)} W/m² (${fmt(profile.resource.wind_mean_kmh)} km/h)<br>
      💧 ${fmt(profile.resource.river_discharge_m3s)} m³/s main river<br>
      🌧 ${fmt(profile.resource.precipitation_mm_year, 0)} mm/yr · ❄ ${fmt(profile.resource.snowfall_cm_year, 0)} cm/yr</div></div>
    </div>
    <h2 style="margin-top:20px">Weather history (monthly; dashed = forecast)</h2>
    <div class="grid three">
      <div class="card"><h3>Solar radiation (MJ/m²/day)</h3><div class="chart-box small"><canvas id="c-rad"></canvas></div></div>
      <div class="card"><h3>Mean wind speed (km/h)</h3><div class="chart-box small"><canvas id="c-wind"></canvas></div></div>
      <div class="card"><h3>Main river discharge (m³/s)</h3><div class="chart-box small"><canvas id="c-river"></canvas></div></div>
    </div>
    <h2 style="margin-top:20px">Installed capacity over time (ICAEN)</h2>
    <div class="grid two">
      <div class="card"><h3>New self-consumption solar per year (MW)</h3><div class="chart-box small"><canvas id="c-self"></canvas></div></div>
      <div class="card"><h3>Production register snapshot (MW, ends 2023)</h3><div class="chart-box small"><canvas id="c-reg"></canvas></div></div>
    </div>
    <div class="card" style="margin-top:16px"><h2>Wind farms and solar plants (${profile.projects.length})</h2><div class="table-wrap" id="projects"></div></div>
    <div id="quality" style="margin-top:16px"></div>
    <dialog id="dlg"><form method="dialog" id="favform"><h2>Follow ${esc(c.name)}</h2>
      <label>Note <input name="note" maxlength="280" value="${esc(fav?.note || "")}"></label>
      <label>Alert me when <select name="alert_metric"><option value="">no alert</option>
        ${["opportunity_all", "opportunity_solar", "opportunity_wind", "opportunity_hydro"].map((m) =>
          `<option ${fav?.alert_metric === m ? "selected" : ""}>${m}</option>`).join("")}</select></label>
      <label>is at least <input name="alert_threshold" type="number" min="0" max="1" step="0.05" value="${fav?.alert_threshold ?? 0.5}"></label>
      <div class="row"><button class="primary" value="save">Save</button>${fav ? '<button value="remove" class="danger">Unfollow</button>' : ""}
      <button value="cancel">Cancel</button></div></form></dialog>`;

  const series = weather.series;
  lineChart($("#c-rad"), series, "radiation_mj_m2", "MJ/m²/day", SERIES[0]);
  lineChart($("#c-wind"), series, "wind_mean_kmh", "km/h", SERIES[0]);
  lineChart($("#c-river"), series, "river_discharge_m3s", "m³/s", SERIES[0]);
  const self = (profile.capacity_trend["self_consumption:solar"] || []).filter((p) => p.year);
  chart($("#c-self"), { type: "bar", data: { labels: self.map((p) => p.year),
    datasets: [{ label: "MW", data: self.map((p) => p.capacity_mw), backgroundColor: SERIES[0] }] },
  options: { plugins: { legend: { display: false } } } });
  const regTechs = ["solar", "wind", "hydro"].filter((t) => profile.capacity_trend[`production_register:${t}`]);
  const years = [...new Set(regTechs.flatMap((t) => profile.capacity_trend[`production_register:${t}`].map((p) => p.year)))].sort();
  chart($("#c-reg"), { type: "line", data: { labels: years, datasets: regTechs.map((t, n) => {
    const points = Object.fromEntries(profile.capacity_trend[`production_register:${t}`].map((p) => [p.year, p.capacity_mw]));
    return { label: TECH_LABEL[t], data: years.map((y) => points[y] ?? null), borderColor: SERIES[n], backgroundColor: SERIES[n] };
  }) } });

  $("#projects").innerHTML = profile.projects.length ? `<table><thead><tr><th>Name</th><th>Type</th><th>Municipality</th>
    <th class="num">MW here</th><th>Status</th><th>Holder</th></tr></thead><tbody>${profile.projects.map((p) => `<tr>
      <td>${esc(p.name)}</td><td>${esc(p.technology)}</td><td>${esc(p.municipality)}</td><td class="num">${fmt(p.capacity_mw, 2)}</td>
      <td><span class="badge ${p.status === "in_service" ? "good" : p.status === "rejected" ? "bad" : "warn"}">${esc(p.status_raw)}</span></td>
      <td class="small">${esc(p.holder)}</td></tr>`).join("")}</tbody></table>` : '<p class="muted">No wind farms or solar plants listed.</p>';
  $("#quality").innerHTML = qualityBox(profile.data_quality);

  $("#follow").addEventListener("click", () => $("#dlg").showModal());
  $("#dlg").addEventListener("close", async () => {
    const action = $("#dlg").returnValue;
    try {
      if (action === "save") {
        const form = Object.fromEntries(new FormData($("#favform")));
        await api.put(`/me/favorites/${code}`, { note: form.note, alert_metric: form.alert_metric || null,
          alert_threshold: form.alert_metric ? Number(form.alert_threshold) : null });
        toast("Saved in My counties");
      } else if (action === "remove") {
        await api.del(`/me/favorites/${code}`);
        toast("No longer following");
      } else return;
      county(main, code);
    } catch (error) { showError(error); }
  });
}

// -------------------------------------------------------------- favorites
export async function favorites(main) {
  const data = await api.get("/me/favorites");
  main.innerHTML = `<h1>My counties</h1><p class="muted">Counties you follow. An alert fires when the chosen
    opportunity score (last 365 days) reaches your threshold.</p>
    <div class="card">${data.items.length ? `<table><thead><tr><th>County</th><th>Note</th><th>Alert</th>
      <th class="num">Current</th><th>Status</th><th></th></tr></thead><tbody>${data.items.map((f) => `<tr>
      <td><a href="#/county/${f.county_code}">${esc(f.county_name)}</a></td><td>${esc(f.note)}</td>
      <td>${f.alert_metric ? `${esc(f.alert_metric)} ≥ ${fmt(f.alert_threshold)}` : "–"}</td>
      <td class="num">${fmt(f.current_value)}</td>
      <td>${f.alert_metric ? (f.alert_triggered ? '<span class="badge good">Triggered</span>' : '<span class="badge">Waiting</span>') : ""}</td>
      <td><button class="link" data-del="${f.county_code}">Remove</button></td></tr>`).join("")}</tbody></table>`
      : '<p>You do not follow any county yet. Open one from the <a href="#/map">map</a> and press “Follow”.</p>'}</div>`;
  main.addEventListener("click", async (e) => {
    if (!e.target.dataset.del) return;
    await api.del(`/me/favorites/${e.target.dataset.del}`);
    favorites(main);
  }, { once: true });
}

// ---------------------------------------------------------------- profile
export async function profile(main) {
  const me = await api.get(`/users/${session.get().userId}`);
  main.innerHTML = `<div class="auth card" style="max-width:480px"><h1>My profile</h1>
    <p class="muted small">Member since ${new Date(me.created_at).toLocaleDateString()} · role ${esc(me.role)}</p>
    <form id="f"><label>Full name <input name="full_name" value="${esc(me.full_name)}" maxlength="120"></label>
    <label>E-mail <input name="email" type="email" value="${esc(me.email)}" required></label>
    <details><summary>Change password</summary><div class="stack" style="margin-top:8px">
      <label>Current password <input name="current_password" type="password" autocomplete="current-password"></label>
      <label>New password <input name="password" type="password" minlength="8" autocomplete="new-password"></label></div></details>
    <div id="err"></div><button class="primary">Save changes</button></form>
    <hr style="margin:20px 0;border:none;border-top:1px solid var(--border)">
    <button id="delete" class="danger">Delete my account</button></div>`;
  $("#f").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.target));
    const body = { full_name: form.full_name, email: form.email };
    if (form.password) Object.assign(body, { password: form.password, current_password: form.current_password });
    try { await api.put(`/users/${me.id}`, body); toast("Profile updated"); } catch (error) { showError(error, $("#err")); }
  });
  $("#delete").addEventListener("click", async () => {
    if (!confirm("Delete your account? You will be logged out.")) return;
    await api.del(`/users/${me.id}`);
    session.clear();
    location.hash = "#/login";
  });
}
