// WattPerWeather single-page app: hash router, navigation and session.
import { api, session } from "./api.js";
import { $, destroyCharts, esc, showError } from "./ui.js";
import * as auth from "./views/auth.js";
import * as atlas from "./views/map.js";
import * as user from "./views/user.js";
import * as admin from "./views/admin.js";

const routes = [
  { path: /^#\/login$/, view: auth.login, public: true },
  { path: /^#\/register$/, view: auth.register, public: true },
  { path: /^#\/map$/, view: atlas.mapView },
  { path: /^#\/ranking$/, view: user.ranking },
  { path: /^#\/pipeline$/, view: user.pipeline },
  { path: /^#\/county\/(\d{2})$/, view: user.county },
  { path: /^#\/favorites$/, view: user.favorites },
  { path: /^#\/profile$/, view: user.profile },
  { path: /^#\/admin\/users$/, view: admin.users, admin: true },
  { path: /^#\/admin\/etl$/, view: admin.etl, admin: true },
  { path: /^#\/admin\/raw$/, view: admin.raw, admin: true },
  { path: /^#\/admin\/usage$/, view: admin.usage, admin: true },
];

function renderChrome() {
  const current = session.get();
  const links = current ? [
    ["#/map", "Atlas"], ["#/ranking", "Ranking"], ["#/pipeline", "Pipeline"], ["#/favorites", "My counties"],
    ...(current.role === "admin" ? [["sep"], ["#/admin/users", "Users"], ["#/admin/etl", "Data & ETL"],
      ["#/admin/raw", "Raw data"], ["#/admin/usage", "Usage"]] : []),
  ] : [];
  $("#nav").innerHTML = links.map(([href, label]) => href === "sep" ? '<span class="sep"></span>'
    : `<a href="${href}" class="${location.hash.startsWith(href) ? "active" : ""}">${label}</a>`).join("");
  $("#session").innerHTML = current
    ? `<a href="#/profile">My profile</a> <span class="badge">${esc(current.role)}</span> <button id="logout">Log out</button>`
    : '<a href="#/login">Log in</a> <a href="#/register">Register</a>';
  $("#logout")?.addEventListener("click", logout);
}

async function logout() {
  const current = session.get();
  try { await api.post("/auth/logout", { refresh_token: current.refresh }, { auth: false }); } catch { /* already invalid */ }
  session.clear();
  location.hash = "#/login";
}

async function checkHealth() {
  const banner = $("#banner");
  try {
    const health = await fetch("/api/health").then((r) => r.json());
    const problems = [];
    if (health.ingestion_service?.status !== "up") problems.push("the ingestion service is unavailable");
    Object.entries(health.sources || {}).forEach(([name, s]) => {
      if (s.status === "failing") problems.push(`${name} is failing (circuit open)`);
      if (s.status === "stale") problems.push(`${name} data is ${s.age_hours} h old`);
    });
    banner.hidden = problems.length === 0;
    banner.className = "banner";
    banner.textContent = problems.length
      ? `Degraded mode: ${problems.join("; ")}. Stored data is still shown, with its age.` : "";
  } catch {
    banner.hidden = false;
    banner.className = "banner error";
    banner.textContent = "The API cannot be reached right now.";
  }
}

async function route() {
  if (!location.hash) { location.hash = session.get() ? "#/map" : "#/login"; return; }
  const match = routes.map((r) => ({ r, m: location.hash.match(r.path) })).find((x) => x.m);
  const current = session.get();
  if (!match) { location.hash = "#/map"; return; }
  if (!match.r.public && !current) { location.hash = "#/login"; return; }
  if (match.r.admin && current?.role !== "admin") { location.hash = "#/map"; return; }
  destroyCharts();
  const main = $("#main");
  main.cleanup?.();                   // stop the previous view's animation loops
  main.cleanup = null;
  document.body.dataset.view = match.r.public ? "auth" : match.r.view === atlas.mapView ? "atlas" : "page";
  renderChrome();
  main.innerHTML = match.r.public || match.r.view === atlas.mapView ? "" : '<p class="muted">Loading…</p>';
  try {
    await match.r.view(main, ...match.m.slice(1));
  } catch (error) {
    if (error.status === 401) { session.clear(); location.hash = "#/login"; return; }
    showError(error, main);
  }
}

window.addEventListener("hashchange", route);
route();
checkHealth();
setInterval(checkHealth, 30000);
