// WattPerWeather single-page app: hash router, navigation and session (interface in Catalan).
import { api, session } from "./api.js";
import { logoSvg } from "./brand.js";
import { icon } from "./icons.js";
import { $, destroyCharts, esc, loading, showError } from "./ui.js";
import * as auth from "./views/auth.js";
import * as atlas from "./views/map.js";
import * as user from "./views/user.js";
import * as admin from "./views/admin.js";
import * as overview from "./views/overview.js";
import { initPalette } from "./palette.js";

const routes = [
  { path: /^#\/login$/, view: auth.login, public: true },
  { path: /^#\/register$/, view: auth.register, public: true },
  { path: /^#\/map$/, view: atlas.mapView },
  { path: /^#\/overview$/, view: overview.overview },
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

// The skip link must not change the hash (it is the router's address bar).
$(".skip-link").addEventListener("click", (e) => { e.preventDefault(); $("#main").focus(); });

$(".brand").innerHTML = `${logoSvg(34)}<span class="wordmark">WattPerWeather</span>`;

function renderChrome() {
  const current = session.get();
  const links = current ? [
    ["#/map", "Atles"], ["#/overview", "Resum"], ["#/ranking", "Rànquing"], ["#/pipeline", "En tràmit"], ["#/favorites", "Preferides"],
    ...(current.role === "admin" ? [["sep"], ["#/admin/users", "Usuaris"], ["#/admin/etl", "Càrregues"],
      ["#/admin/raw", "Dades"], ["#/admin/usage", "Ús"]] : []),
  ] : [];
  $("#nav").innerHTML = links.map(([href, label]) => href === "sep" ? '<span class="sep"></span>'
    : `<a href="${href}" class="${location.hash.startsWith(href) ? "active" : ""}">${label}</a>`).join("");
  $("#session").innerHTML = current
    ? `<a href="#/profile">${icon("user", 16)} El meu perfil</a> <span class="badge">${current.role === "admin" ? "administrador" : "usuari"}</span>
       <button id="logout" class="ghost">${icon("logout", 16)}<span class="lbl">Surt</span></button>`
    : '<a href="#/login">Entra</a> <a href="#/register">Registra\'t</a>';
  $("#logout")?.addEventListener("click", logout);
  const search = $("#open-search");
  search.hidden = !current;
  search.querySelector(".ico-slot").innerHTML = icon("search", 16);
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
    if (health.ingestion_service?.status !== "up") problems.push("el servei de càrrega no respon");
    Object.entries(health.sources || {}).forEach(([name, s]) => {
      const label = name === "openmeteo" ? "Open-Meteo" : "ICAEN";
      if (s.status === "failing") problems.push(`${label} falla (circuit obert)`);
      if (s.status === "stale") problems.push(`les dades de ${label} tenen ${s.age_hours} h`);
    });
    banner.hidden = problems.length === 0;
    banner.className = "banner";
    banner.textContent = problems.length
      ? `Mode degradat: ${problems.join("; ")}. Es mostren les dades desades, amb la seva antiguitat.` : "";
  } catch {
    banner.hidden = false;
    banner.className = "banner error";
    banner.textContent = "No es pot arribar a l'API ara mateix.";
  }
}

async function render(match) {
  const current = session.get();
  destroyCharts();
  const main = $("#main");
  main.cleanup?.();                   // stop the previous view's animation loops
  main.cleanup = null;
  const isAtlas = match.r.view === atlas.mapView;
  document.body.dataset.view = match.r.public ? "auth" : isAtlas ? "atlas" : "page";
  renderChrome();
  main.innerHTML = match.r.public || isAtlas ? "" : loading();
  try {
    await match.r.view(main, ...match.m.slice(1));
  } catch (error) {
    if (error.status === 401) { session.clear(); location.hash = "#/login"; return; }
    showError(error, main);
  }
}

async function route() {
  if (!location.hash) { location.hash = session.get() ? "#/map" : "#/login"; return; }
  const match = routes.map((r) => ({ r, m: location.hash.match(r.path) })).find((x) => x.m);
  const current = session.get();
  if (!match) { location.hash = "#/map"; return; }
  if (!match.r.public && !current) { location.hash = "#/login"; return; }
  if (match.r.admin && current?.role !== "admin") { location.hash = "#/map"; return; }
  // Cross-fade between screens where the browser supports it. Never on the first screen, and never at the price of a blank page:
  // if the browser has not started the transition within half a second (hidden tab, skipped transition), the screen is drawn directly.
  const first = !document.body.dataset.view;
  if (!first && document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    let rendered = false;
    const transition = document.startViewTransition(() => { if (rendered) return undefined; rendered = true; return render(match); });   // runs at most once
    transition.ready.catch(() => {}); transition.finished.catch(() => {});
    const waited = await Promise.race([transition.updateCallbackDone.then(() => "done", () => "failed"), new Promise((resolve) => setTimeout(() => resolve("late"), 500))]);
    if (!rendered && waited !== "done") { rendered = true; transition.skipTransition(); await render(match); }
    else if (waited === "late") await transition.updateCallbackDone.catch(() => {});
  } else await render(match);
}

initPalette(() => session.get());
window.addEventListener("hashchange", route);
route();
checkHealth();
setInterval(checkHealth, 30000);
