// Panell d'administració: usuaris (CRUD), càrregues amb progrés en directe, dades en brut i estadístiques d'ús.
import { api, caDetail, streamEvents } from "../api.js";
import { icon } from "../icons.js";
import { $, SERIES, TECH_NAME, chart, esc, fmt, fmtDate, pager, showError, toast } from "../ui.js";

// ------------------------------------------------------------------ users
export async function users(main, page = 1) {
  const filters = users.filters ||= { role: "", q: "", include_deleted: false };
  const data = await api.get("/users", { page, limit: 15, role: filters.role, q: filters.q,
    include_deleted: filters.include_deleted || undefined });
  main.innerHTML = `<div class="row spread"><h1>Usuaris</h1><button class="primary" id="new">${icon("plus", 16)}Nou usuari</button></div>
    <div class="filters"><label>Cerca <input name="q" value="${esc(filters.q)}" placeholder="correu o nom"></label>
      <label>Rol <select name="role"><option value="">tots</option>
        ${["user", "admin"].map((r) => `<option value="${r}" ${filters.role === r ? "selected" : ""}>${ROLE[r]}</option>`).join("")}</select></label>
      <label class="check"><span><input type="checkbox" name="include_deleted" ${filters.include_deleted ? "checked" : ""}> mostra els esborrats</span></label></div>
    <div class="card"><table><thead><tr><th>ID</th><th>Correu</th><th>Nom</th><th>Rol</th><th>Estat</th>
      <th>Darrera entrada</th><th></th></tr></thead><tbody>${data.items.map((u) => `<tr>
      <td>${u.id}</td><td>${esc(u.email)}</td><td>${esc(u.full_name)}</td>
      <td><select data-role="${u.id}" ${u.deleted_at ? "disabled" : ""}>${["user", "admin"].map((r) =>
        `<option value="${r}" ${u.role === r ? "selected" : ""}>${ROLE[r]}</option>`).join("")}</select></td>
      <td>${u.deleted_at ? '<span class="badge bad">esborrat</span>' : u.is_active ? '<span class="badge good">actiu</span>' : '<span class="badge warn">desactivat</span>'}</td>
      <td class="small">${fmtDate(u.last_login_at)}</td>
      <td><div class="row">${u.deleted_at ? "" : `<button class="link" data-edit="${u.id}">Edita</button>
        <button class="link" data-toggle="${u.id}" data-active="${u.is_active}">${u.is_active ? "Desactiva" : "Activa"}</button>
        <button class="link" data-del="${u.id}">Esborra</button>`}</div></td></tr>`).join("")}</tbody></table>
      <div id="pager"></div></div>
    <dialog id="dlg"><form method="dialog" id="uform"><h2 id="dlg-title">Nou usuari</h2>
      <label>Correu <input name="email" type="email" required></label>
      <label>Nom complet <input name="full_name" maxlength="120"></label>
      <label>Contrasenya <input name="password" type="password" minlength="8"></label>
      <label id="role-field">Rol <select name="role"><option value="user">usuari</option><option value="admin">administrador</option></select></label>
      <div class="row"><button class="primary" value="save">Desa</button><button value="cancel" formnovalidate>Cancel·la</button></div>
    </form></dialog>`;
  $("#pager").append(pager({ ...data, page: data.page }, (p) => users(main, p)));

  main.querySelectorAll(".filters input, .filters select").forEach((el) => el.addEventListener("change", () => {
    filters[el.name] = el.type === "checkbox" ? el.checked : el.value;
    users(main, 1);
  }));

  let editing = null;
  const dialog = $("#dlg");
  const form = $("#uform");
  $("#new").addEventListener("click", () => {
    editing = null;
    form.reset();
    $("#dlg-title").textContent = "Nou usuari";
    form.password.required = true;
    $("#role-field").hidden = false;
    dialog.showModal();
  });
  dialog.addEventListener("close", async () => {
    if (dialog.returnValue !== "save") return;
    const values = Object.fromEntries(new FormData(form));
    try {
      if (editing) {
        const body = { email: values.email, full_name: values.full_name };
        if (values.password) body.password = values.password;
        await api.put(`/users/${editing}`, body);
      } else {
        await api.post("/auth/register", values);
      }
      toast("Usuari desat");
      users(main, page);
    } catch (error) { showError(error); }
  });

  main.querySelector("table").addEventListener("click", async (e) => {
    const { edit, toggle, del, active } = e.target.dataset;
    try {
      if (edit) {
        const u = data.items.find((x) => x.id === Number(edit));
        editing = u.id;
        form.reset();
        form.email.value = u.email;
        form.full_name.value = u.full_name;
        form.password.required = false;
        $("#role-field").hidden = true;
        $("#dlg-title").textContent = `Edita l'usuari ${u.id}`;
        dialog.showModal();
      } else if (toggle) {
        await api.put(`/users/${toggle}`, { is_active: active !== "true" });
        users(main, page);
      } else if (del && confirm(`Vols esborrar l'usuari ${del}? Es pot recuperar des de la base de dades.`)) {
        await api.del(`/users/${del}`);
        users(main, page);
      }
    } catch (error) { showError(error); }
  });
  main.querySelectorAll("select[data-role]").forEach((el) => el.addEventListener("change", async () => {
    try { await api.put(`/users/${el.dataset.role}/role`, { role: el.value }); toast("Rol canviat"); } catch (error) {
      showError(error);
      users(main, page);
    }
  }));
}

// -------------------------------------------------------------------- ETL
const SOURCES = { openmeteo: "Open-Meteo (clima i rius)", icaen: "ICAEN, dades obertes (centrals)" };
const ROLE = { user: "usuari", admin: "administrador" };
const STATUS = { ok: "correcte", failing: "falla", stale: "antiga", never_ran: "mai executada", up: "actiu", down: "caigut", degraded: "degradat", unavailable: "no disponible",
  succeeded: "correcte", failed: "fallida", running: "en curs", queued: "en cua" };
const st = (value) => STATUS[value] || value;
let watcher = null;

export async function etl(main) {
  watcher?.abort();
  const health = await fetch("/api/health").then((r) => r.json());
  const histories = await Promise.all(Object.keys(SOURCES).map((s) => api.get(`/etl/${s}/history`, { limit: 8 })));
  main.innerHTML = `<h1>Fonts de dades i càrregues</h1>
    <div class="grid kpis">
      <div class="card kpi"><div class="label">Base de dades</div><div class="value">${esc(st(health.database.status))}</div>
        <div class="sub">${health.database.latency_ms ?? "–"} ms de resposta</div></div>
      <div class="card kpi"><div class="label">Servei de càrrega (gRPC)</div><div class="value">${esc(st(health.ingestion_service.status))}</div>
        <div class="sub">${esc(health.ingestion_service.error ? "No respon; es serveixen les dades desades" : `versió ${health.ingestion_service.version}`)}</div></div>
      <div class="card kpi"><div class="label">Plataforma</div><div class="value">${esc(st(health.status))}</div><div class="sub">GET /health</div></div>
    </div>
    <div class="grid two" style="margin-top:16px">${Object.entries(SOURCES).map(([source, label], n) => {
      const s = health.sources[source];
      const cls = s.status === "ok" ? "good" : s.status === "failing" || s.status === "never_ran" ? "bad" : "warn";
      return `<div class="card" id="src-${source}"><div class="row spread"><h2>${label}</h2><span class="badge ${cls}">${esc(st(s.status))}</span></div>
        <p class="small">Darrer èxit: <b>${fmtDate(s.last_successful_run)}</b> (fa ${s.age_hours ?? "–"} h) ·
          circuit <b>${esc(s.circuit_state === "closed" ? "tancat" : s.circuit_state === "open" ? "obert" : s.circuit_state)}</b> · propera càrrega: ${fmtDate(s.next_scheduled_run)}</p>
        ${s.last_error ? `<p class="small error-text">Darrer error (${fmtDate(s.last_error_at)}): ${esc(s.last_error.slice(0, 300))}</p>` : ""}
        <div class="row"><button class="primary" data-run="${source}">${icon("play", 15)}Carrega ara</button><span class="small muted" id="status-${source}"></span></div>
        <div class="progress" style="margin:10px 0"><div id="bar-${source}" style="width:0"></div></div>
        <div class="log" id="log-${source}" hidden></div>
        <h3 style="margin-top:12px">Historial</h3>
        <table><thead><tr><th>Inici</th><th>Origen</th><th>Estat</th><th class="num">Llegits</th><th class="num">Desats</th><th class="num">Errors</th></tr></thead>
        <tbody>${histories[n].items.map((r) => `<tr title="${esc(r.error || "")}"><td class="small">${fmtDate(r.started_at || r.created_at)}</td>
          <td>${r.trigger === "schedule" ? "planificada" : "manual"}</td><td><span class="badge ${r.status === "succeeded" ? "good" : r.status === "failed" ? "bad" : "warn"}">${esc(st(r.status))}</span></td>
          <td class="num">${fmt(r.fetched, 0)}</td><td class="num">${fmt(r.stored, 0)}</td><td class="num">${r.errors}</td></tr>`).join("")}</tbody></table>
        <p class="small muted">${histories[n].pagination.total} càrregues en total</p></div>`;
    }).join("")}</div>`;

  main.querySelectorAll("[data-run]").forEach((button) => button.addEventListener("click", async () => {
    const source = button.dataset.run;
    button.disabled = true;
    try {
      const run = await api.post(`/etl/${source}/run`, undefined, { headers: { "Idempotency-Key": crypto.randomUUID() } });
      follow(source, run.run_id, main);
    } catch (error) {
      button.disabled = false;
      showError(error);
    }
  }));
}

async function follow(source, runId, main) {
  const log = $(`#log-${source}`);
  const bar = $(`#bar-${source}`);
  log.hidden = false;
  log.textContent = `càrrega ${runId}\n`;
  watcher = new AbortController();
  let pulse = 5;
  try {
    await streamEvents(`/etl/runs/${runId}/events`, (event, isError) => {
      if (isError) { log.textContent += `error del flux: ${event.message}\n`; return; }
      pulse = Math.min(95, pulse + 3);
      bar.style.width = `${event.finished ? 100 : pulse}%`;
      $(`#status-${source}`).textContent = `${st(event.status)} · llegits ${event.fetched} · desats ${event.stored} · errors ${event.errors}`;
      log.textContent += `${new Date().toLocaleTimeString()}  ${event.message}\n`;
      log.scrollTop = log.scrollHeight;
      if (event.finished) {
        toast(`${source}: càrrega ${st(event.status)}`);
        setTimeout(() => { if (location.hash === "#/admin/etl") etl(main); }, 2500);
      }
    }, watcher.signal);
  } catch (error) {
    if (error.name !== "AbortError") log.textContent += `error: ${error.message}\n`;
  }
}

// --------------------------------------------------------------- raw data
export async function raw(main, page = 1) {
  const f = raw.filters ||= { dataset: "weather_daily", county: "", technology: "" };
  const data = await api.get(`/admin/raw/${f.dataset}`, { page, limit: 50, county: f.county || undefined,
    technology: ["energy_projects", "capacity_aggregates"].includes(f.dataset) ? f.technology || undefined : undefined });
  const columns = data.items.length ? Object.keys(data.items[0]) : [];
  main.innerHTML = `<h1>Dades en brut</h1>
    <div class="filters"><label>Conjunt de dades <select name="dataset">${["weather_daily", "river_discharge_daily", "energy_projects",
      "capacity_aggregates"].map((d) => `<option ${f.dataset === d ? "selected" : ""}>${d}</option>`).join("")}</select></label>
      <label>Codi de comarca <input name="county" value="${esc(f.county)}" placeholder="p. ex. 33" maxlength="2" size="4"></label>
      <label>Tecnologia <select name="technology"><option value="">totes</option>${["solar", "wind", "hydro"].map((t) =>
        `<option value="${t}" ${f.technology === t ? "selected" : ""}>${TECH_NAME[t]}</option>`).join("")}</select></label></div>
    <div class="card"><div class="table-wrap"><table><thead><tr>${columns.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead>
      <tbody>${data.items.map((row) => `<tr>${columns.map((c) => `<td class="small">${esc(row[c])}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
      <div id="pager"></div></div>`;
  $("#pager").append(pager(data.pagination, (p) => raw(main, p)));
  main.querySelectorAll(".filters input, .filters select").forEach((el) => el.addEventListener("change", () => {
    f[el.name] = el.value;
    raw(main, 1);
  }));
}

// ------------------------------------------------------------------ usage
export async function usage(main) {
  const hours = usage.hours ||= 24;
  const data = await api.get("/admin/usage", { hours });
  const t = data.totals;
  main.innerHTML = `<div class="row spread"><h1>Ús de la plataforma</h1>
    <label>Finestra <select id="hours">${[1, 6, 24, 168, 720].map((h) => `<option value="${h}" ${h === hours ? "selected" : ""}>darreres ${h} h</option>`).join("")}</select></label></div>
    <div class="grid kpis">
      <div class="card kpi"><div class="label">Peticions</div><div class="value">${fmt(t.requests, 0)}</div></div>
      <div class="card kpi"><div class="label">Taxa d'errors (≥400)</div><div class="value">${fmt(t.error_rate * 100, 2)} %</div>
        <div class="sub">errors del servidor (≥500): ${fmt(t.server_error_rate * 100, 2)} %</div></div>
      <div class="card kpi"><div class="label">Latència mitjana</div><div class="value">${fmt(t.avg_ms, 1)} ms</div></div>
      <div class="card kpi"><div class="label">Memòria cau de l'anàlisi</div><div class="value">${data.analytics_cache.enabled ? "activada" : "desactivada"}</div>
        <div class="sub">aquest procés: ${data.analytics_cache.hits} encerts / ${data.analytics_cache.misses} fallades</div></div>
    </div>
    <div class="grid two" style="margin-top:16px">
      <div class="card"><h2>Peticions per hora</h2><div class="chart-box"><canvas id="timeline"></canvas></div></div>
      <div class="card"><h2>Peticions per usuari (els 50 primers)</h2><div class="table-wrap" style="max-height:300px"><table>
        <thead><tr><th>Usuari</th><th class="num">Peticions</th><th class="num">Errors</th></tr></thead><tbody>
        ${data.per_user.map((u) => `<tr><td>${esc(u.email || "anònim")}</td><td class="num">${fmt(u.requests, 0)}</td>
          <td class="num">${fmt(u.errors, 0)}</td></tr>`).join("")}</tbody></table></div></div>
    </div>
    <div class="card" style="margin-top:16px"><h2>Per endpoint</h2><div class="table-wrap"><table><thead><tr><th>Endpoint</th>
      <th class="num">Peticions</th><th class="num">Taxa d'errors</th><th class="num">Mitjana ms</th><th class="num">p50 ms</th>
      <th class="num">p95 ms</th><th class="num">Màx. ms</th></tr></thead><tbody>${data.per_endpoint.map((e) => `<tr>
      <td><code>${esc(e.method)} ${esc(e.path)}</code></td><td class="num">${fmt(e.requests, 0)}</td>
      <td class="num">${fmt(e.error_rate * 100, 1)} %</td><td class="num">${fmt(e.avg_ms, 1)}</td>
      <td class="num">${fmt(e.p50_ms, 1)}</td><td class="num">${fmt(e.p95_ms, 1)}</td><td class="num">${fmt(e.max_ms, 0)}</td></tr>`).join("")}
      </tbody></table></div></div>`;
  chart($("#timeline"), {
    type: "line",
    data: { labels: data.timeline.map((p) => String(p.hour).slice(5, 16).replace("T", " ")),
      datasets: [
        { label: "Peticions", data: data.timeline.map((p) => p.requests), borderColor: SERIES[0], backgroundColor: SERIES[0] },
        { label: "Errors", data: data.timeline.map((p) => p.errors), borderColor: "#b42f26", backgroundColor: "#b42f26" },
      ] },
    options: { scales: { y: { beginAtZero: true, title: { display: true, text: "peticions" } } } },
  });
  $("#hours").addEventListener("change", (e) => { usage.hours = Number(e.target.value); usage(main); });
}
