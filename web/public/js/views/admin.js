// Admin dashboard: users (CRUD), ETL control with live progress, raw data, usage statistics.
import { api, streamEvents } from "../api.js";
import { $, SERIES, chart, esc, fmt, fmtDate, pager, showError, toast } from "../ui.js";

// ------------------------------------------------------------------ users
export async function users(main, page = 1) {
  const filters = users.filters ||= { role: "", q: "", include_deleted: false };
  const data = await api.get("/users", { page, limit: 15, role: filters.role, q: filters.q,
    include_deleted: filters.include_deleted || undefined });
  main.innerHTML = `<div class="row spread"><h1>Users</h1><button class="primary" id="new">+ New user</button></div>
    <div class="filters"><label>Search <input name="q" value="${esc(filters.q)}" placeholder="e-mail or name"></label>
      <label>Role <select name="role"><option value="">all</option>
        ${["user", "admin"].map((r) => `<option ${filters.role === r ? "selected" : ""}>${r}</option>`).join("")}</select></label>
      <label><span><input type="checkbox" name="include_deleted" ${filters.include_deleted ? "checked" : ""}> show deleted</span></label></div>
    <div class="card"><table><thead><tr><th>ID</th><th>E-mail</th><th>Name</th><th>Role</th><th>Status</th>
      <th>Last login</th><th></th></tr></thead><tbody>${data.items.map((u) => `<tr>
      <td>${u.id}</td><td>${esc(u.email)}</td><td>${esc(u.full_name)}</td>
      <td><select data-role="${u.id}" ${u.deleted_at ? "disabled" : ""}>${["user", "admin"].map((r) =>
        `<option ${u.role === r ? "selected" : ""}>${r}</option>`).join("")}</select></td>
      <td>${u.deleted_at ? '<span class="badge bad">deleted</span>' : u.is_active ? '<span class="badge good">active</span>' : '<span class="badge warn">disabled</span>'}</td>
      <td class="small">${fmtDate(u.last_login_at)}</td>
      <td class="row">${u.deleted_at ? "" : `<button class="link" data-edit="${u.id}">Edit</button>
        <button class="link" data-toggle="${u.id}" data-active="${u.is_active}">${u.is_active ? "Disable" : "Enable"}</button>
        <button class="link" data-del="${u.id}">Delete</button>`}</td></tr>`).join("")}</tbody></table>
      <div id="pager"></div></div>
    <dialog id="dlg"><form method="dialog" id="uform"><h2 id="dlg-title">New user</h2>
      <label>E-mail <input name="email" type="email" required></label>
      <label>Full name <input name="full_name" maxlength="120"></label>
      <label>Password <input name="password" type="password" minlength="8"></label>
      <label id="role-field">Role <select name="role"><option>user</option><option>admin</option></select></label>
      <div class="row"><button class="primary" value="save">Save</button><button value="cancel" formnovalidate>Cancel</button></div>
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
    $("#dlg-title").textContent = "New user";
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
      toast("User saved");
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
        $("#dlg-title").textContent = `Edit user ${u.id}`;
        dialog.showModal();
      } else if (toggle) {
        await api.put(`/users/${toggle}`, { is_active: active !== "true" });
        users(main, page);
      } else if (del && confirm(`Soft-delete user ${del}?`)) {
        await api.del(`/users/${del}`);
        users(main, page);
      }
    } catch (error) { showError(error); }
  });
  main.querySelectorAll("select[data-role]").forEach((el) => el.addEventListener("change", async () => {
    try { await api.put(`/users/${el.dataset.role}/role`, { role: el.value }); toast("Role changed"); } catch (error) {
      showError(error);
      users(main, page);
    }
  }));
}

// -------------------------------------------------------------------- ETL
const SOURCES = { openmeteo: "Open-Meteo (weather + rivers)", icaen: "ICAEN open data (plants)" };
let watcher = null;

export async function etl(main) {
  watcher?.abort();
  const health = await fetch("/api/health").then((r) => r.json());
  const histories = await Promise.all(Object.keys(SOURCES).map((s) => api.get(`/etl/${s}/history`, { limit: 8 })));
  main.innerHTML = `<h1>Data sources and ETL</h1>
    <div class="grid kpis">
      <div class="card kpi"><div class="label">Database</div><div class="value">${esc(health.database.status)}</div>
        <div class="sub">${health.database.latency_ms ?? "–"} ms ping</div></div>
      <div class="card kpi"><div class="label">Ingestion service (gRPC)</div><div class="value">${esc(health.ingestion_service.status)}</div>
        <div class="sub">${esc(health.ingestion_service.error || `version ${health.ingestion_service.version}`)}</div></div>
      <div class="card kpi"><div class="label">Platform</div><div class="value">${esc(health.status)}</div><div class="sub">GET /health</div></div>
    </div>
    <div class="grid two" style="margin-top:16px">${Object.entries(SOURCES).map(([source, label], n) => {
      const s = health.sources[source];
      const cls = s.status === "ok" ? "good" : s.status === "failing" || s.status === "never_ran" ? "bad" : "warn";
      return `<div class="card" id="src-${source}"><div class="row spread"><h2>${label}</h2><span class="badge ${cls}">${esc(s.status)}</span></div>
        <p class="small">Last success: <b>${fmtDate(s.last_successful_run)}</b> (${s.age_hours ?? "–"} h ago) ·
          circuit <b>${esc(s.circuit_state)}</b> · next scheduled: ${fmtDate(s.next_scheduled_run)}</p>
        ${s.last_error ? `<p class="small error-text">Last error (${fmtDate(s.last_error_at)}): ${esc(s.last_error.slice(0, 300))}</p>` : ""}
        <div class="row"><button class="primary" data-run="${source}">Run now</button><span class="small muted" id="status-${source}"></span></div>
        <div class="progress" style="margin:10px 0"><div id="bar-${source}" style="width:0"></div></div>
        <div class="log" id="log-${source}" hidden></div>
        <h3 style="margin-top:12px">History</h3>
        <table><thead><tr><th>Started</th><th>Trigger</th><th>Status</th><th class="num">Fetched</th><th class="num">Stored</th><th class="num">Errors</th></tr></thead>
        <tbody>${histories[n].items.map((r) => `<tr title="${esc(r.error || "")}"><td class="small">${fmtDate(r.started_at || r.created_at)}</td>
          <td>${esc(r.trigger)}</td><td><span class="badge ${r.status === "succeeded" ? "good" : r.status === "failed" ? "bad" : "warn"}">${esc(r.status)}</span></td>
          <td class="num">${fmt(r.fetched, 0)}</td><td class="num">${fmt(r.stored, 0)}</td><td class="num">${r.errors}</td></tr>`).join("")}</tbody></table>
        <p class="small muted">${histories[n].pagination.total} runs in total</p></div>`;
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
  log.textContent = `run ${runId}\n`;
  watcher = new AbortController();
  let pulse = 5;
  try {
    await streamEvents(`/etl/runs/${runId}/events`, (event, isError) => {
      if (isError) { log.textContent += `stream error: ${event.message}\n`; return; }
      pulse = Math.min(95, pulse + 3);
      bar.style.width = `${event.finished ? 100 : pulse}%`;
      $(`#status-${source}`).textContent = `${event.status} · fetched ${event.fetched} · stored ${event.stored} · errors ${event.errors}`;
      log.textContent += `${new Date().toLocaleTimeString()}  ${event.message}\n`;
      log.scrollTop = log.scrollHeight;
      if (event.finished) {
        toast(`${source}: run ${event.status}`);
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
  main.innerHTML = `<h1>Raw stored data</h1>
    <div class="filters"><label>Dataset <select name="dataset">${["weather_daily", "river_discharge_daily", "energy_projects",
      "capacity_aggregates"].map((d) => `<option ${f.dataset === d ? "selected" : ""}>${d}</option>`).join("")}</select></label>
      <label>County code <input name="county" value="${esc(f.county)}" placeholder="e.g. 33" maxlength="2" size="4"></label>
      <label>Technology <select name="technology"><option value="">all</option>${["solar", "wind", "hydro"].map((t) =>
        `<option ${f.technology === t ? "selected" : ""}>${t}</option>`).join("")}</select></label></div>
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
  main.innerHTML = `<div class="row spread"><h1>Platform usage</h1>
    <label>Window <select id="hours">${[1, 6, 24, 168, 720].map((h) => `<option value="${h}" ${h === hours ? "selected" : ""}>last ${h} h</option>`).join("")}</select></label></div>
    <div class="grid kpis">
      <div class="card kpi"><div class="label">Requests</div><div class="value">${fmt(t.requests, 0)}</div></div>
      <div class="card kpi"><div class="label">Error rate (≥400)</div><div class="value">${fmt(t.error_rate * 100, 2)} %</div>
        <div class="sub">server errors (≥500): ${fmt(t.server_error_rate * 100, 2)} %</div></div>
      <div class="card kpi"><div class="label">Mean latency</div><div class="value">${fmt(t.avg_ms, 1)} ms</div></div>
      <div class="card kpi"><div class="label">Analytics cache</div><div class="value">${data.analytics_cache.enabled ? "on" : "off"}</div>
        <div class="sub">this worker: ${data.analytics_cache.hits} hits / ${data.analytics_cache.misses} misses</div></div>
    </div>
    <div class="grid two" style="margin-top:16px">
      <div class="card"><h2>Requests per hour</h2><div class="chart-box"><canvas id="timeline"></canvas></div></div>
      <div class="card"><h2>Requests per user (top 50)</h2><div class="table-wrap" style="max-height:300px"><table>
        <thead><tr><th>User</th><th class="num">Requests</th><th class="num">Errors</th></tr></thead><tbody>
        ${data.per_user.map((u) => `<tr><td>${esc(u.email || "anonymous")}</td><td class="num">${fmt(u.requests, 0)}</td>
          <td class="num">${fmt(u.errors, 0)}</td></tr>`).join("")}</tbody></table></div></div>
    </div>
    <div class="card" style="margin-top:16px"><h2>Per endpoint</h2><div class="table-wrap"><table><thead><tr><th>Endpoint</th>
      <th class="num">Requests</th><th class="num">Error rate</th><th class="num">Mean ms</th><th class="num">p50 ms</th>
      <th class="num">p95 ms</th><th class="num">Max ms</th></tr></thead><tbody>${data.per_endpoint.map((e) => `<tr>
      <td><code>${esc(e.method)} ${esc(e.path)}</code></td><td class="num">${fmt(e.requests, 0)}</td>
      <td class="num">${fmt(e.error_rate * 100, 1)} %</td><td class="num">${fmt(e.avg_ms, 1)}</td>
      <td class="num">${fmt(e.p50_ms, 1)}</td><td class="num">${fmt(e.p95_ms, 1)}</td><td class="num">${fmt(e.max_ms, 0)}</td></tr>`).join("")}
      </tbody></table></div></div>`;
  chart($("#timeline"), {
    type: "line",
    data: { labels: data.timeline.map((p) => String(p.hour).slice(5, 16).replace("T", " ")),
      datasets: [
        { label: "Requests", data: data.timeline.map((p) => p.requests), borderColor: SERIES[0], backgroundColor: SERIES[0] },
        { label: "Errors", data: data.timeline.map((p) => p.errors), borderColor: "#b42f26", backgroundColor: "#b42f26" },
      ] },
    options: { scales: { y: { beginAtZero: true, title: { display: true, text: "requests" } } } },
  });
  $("#hours").addEventListener("change", (e) => { usage.hours = Number(e.target.value); usage(main); });
}
