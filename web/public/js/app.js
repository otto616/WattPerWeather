// WattPerWeather single-page app: hash router, side navigation, theme and session (interface in Catalan).
import { api, session } from "./api.js";
import { logoSvg } from "./brand.js";
import { icon } from "./icons.js";
import { initPalette } from "./palette.js";
import { theme, toggleTheme, onTheme } from "./theme.js";
import { $, destroyCharts, esc, loading, showError } from "./ui.js";
import * as admin from "./views/admin.js";
import * as auth from "./views/auth.js";
import * as atlas from "./views/map.js";
import * as overview from "./views/overview.js";
import * as user from "./views/user.js";

const routes = [
  { path: /^#\/login$/, view: auth.login, public: true, title: "Entra" },
  { path: /^#\/register$/, view: auth.register, public: true, title: "Crea el compte" },
  { path: /^#\/map$/, view: atlas.mapView, title: "Atles d'oportunitats" },
  { path: /^#\/overview$/, view: overview.overview, title: "Resum de Catalunya" },
  { path: /^#\/ranking$/, view: user.ranking, title: "Rànquing" },
  { path: /^#\/pipeline$/, view: user.pipeline, title: "Projectes en tràmit" },
  { path: /^#\/county\/(\d{2})$/, view: user.county, title: "Comarca" },
  { path: /^#\/favorites$/, view: user.favorites, title: "Les meves comarques" },
  { path: /^#\/profile$/, view: user.profile, title: "El meu perfil" },
  { path: /^#\/admin\/users$/, view: admin.users, admin: true, title: "Administració · Usuaris" },
  { path: /^#\/admin\/etl$/, view: admin.etl, admin: true, title: "Administració · Càrregues" },
  { path: /^#\/admin\/raw$/, view: admin.raw, admin: true, title: "Administració · Dades en brut" },
  { path: /^#\/admin\/usage$/, view: admin.usage, admin: true, title: "Administració · Ús" },
];

const NAV = [
  { items: [["#/map", "Atles", "map"], ["#/overview", "Resum", "layers"], ["#/ranking", "Rànquing", "chart"], ["#/pipeline", "En tràmit", "clock"], ["#/favorites", "Preferides", "star"]] },
  { title: "Administració", admin: true, items: [["#/admin/users", "Usuaris", "users"], ["#/admin/etl", "Càrregues", "refresh"], ["#/admin/raw", "Dades", "db"], ["#/admin/usage", "Ús", "activity"]] },
];
const TABS = [["#/map", "Atles", "map"], ["#/overview", "Resum", "layers"], ["#/ranking", "Rànquing", "chart"], ["#/pipeline", "En tràmit", "clock"]];

// The skip link must not change the hash (it is the router's address bar).
$(".skip-link").addEventListener("click", (e) => { e.preventDefault(); $("#main").focus(); });
document.querySelectorAll(".brand").forEach((b) => { b.innerHTML = `${logoSvg(34)}<span class="wordmark">WattPerWeather</span>`; });

// ------------------------------------------------------------------ side rail (open / collapsed, remembered)
const root = document.documentElement;
const savedRail = (() => { try { return localStorage.getItem("wpw.rail"); } catch { return null; } })();
function setRail(state, remember = false) {
  root.dataset.rail = state;
  $("#rail-toggle").setAttribute("aria-expanded", String(state === "open"));
  $("#rail-toggle").setAttribute("aria-label", state === "open" ? "Redueix el menú" : "Amplia el menú");
  $("#rail-toggle .lbl").textContent = state === "open" ? "Redueix" : "Amplia";
  if (remember) { try { localStorage.setItem("wpw.rail", state); } catch { /* private mode */ } }
}
$("#rail-toggle .ico-slot").innerHTML = icon("panel", 18);
$("#rail-toggle").addEventListener("click", () => setRail(root.dataset.rail === "open" ? "collapsed" : "open", true));
setRail(savedRail || (window.innerWidth >= 1280 ? "open" : "collapsed"));

// ------------------------------------------------------------------ theme
const syncThemeButton = () => {
  const dark = theme() === "dark";
  $("#theme").innerHTML = icon(dark ? "sun" : "moon", 18);
  $("#theme").setAttribute("aria-label", dark ? "Passa al tema clar" : "Passa al tema fosc");
  $("#theme").title = dark ? "Tema clar" : "Tema fosc";
};
$("#theme").addEventListener("click", toggleTheme);
onTheme(syncThemeButton);
syncThemeButton();

// ------------------------------------------------------------------ chrome
const active = (href) => location.hash === href || location.hash.startsWith(`${href}/`);
const link = ([href, label, ic]) => `<a href="${href}" class="${active(href) ? "active" : ""}" ${active(href) ? 'aria-current="page"' : ""} title="${label}">${icon(ic, 20)}<span>${label}</span></a>`;

function renderChrome(match) {
  const current = session.get();
  $("#rail").hidden = !current;
  $("#tabbar").hidden = !current;
  $("#nav").innerHTML = current ? NAV.filter((g) => !g.admin || current.role === "admin").map((g) =>
    `${g.title ? `<p class="nav-group">${g.title}</p>` : ""}${g.items.map(link).join("")}`).join("") : "";
  $("#crumb").textContent = current ? (match?.r.title || "") : "";
  $("#tabbar").innerHTML = current ? `${TABS.map(link).join("")}<button id="more-btn" aria-haspopup="dialog">${icon("more", 20)}<span>Més</span></button>` : "";
  $("#session").innerHTML = current
    ? `<a class="who" href="#/profile" title="El meu perfil" aria-label="El meu perfil">${icon("user", 18)}<span class="lbl">${current.role === "admin" ? "Administrador" : "Usuari"}</span></a>
       <button id="logout" class="icon-btn ghost" aria-label="Surt" title="Surt">${icon("logout", 18)}</button>`
    : '<a href="#/login">Entra</a> <a href="#/register">Registra\'t</a>';
  $("#logout")?.addEventListener("click", logout);
  const search = $("#open-search");
  search.hidden = !current;
  search.querySelector(".ico-slot").innerHTML = icon("search", 16);
  $("#more-btn")?.addEventListener("click", openMore);
}

function openMore() {
  const current = session.get();
  const sheet = $("#more");
  const items = [["#/favorites", "Preferides", "star"], ["#/profile", "El meu perfil", "user"],
    ...(current.role === "admin" ? [["#/admin/users", "Usuaris", "users"], ["#/admin/etl", "Càrregues", "refresh"], ["#/admin/raw", "Dades en brut", "db"], ["#/admin/usage", "Ús", "activity"]] : [])];
  sheet.innerHTML = `<h2>Més</h2><div class="sheet-list">${items.map(([href, label, ic]) => `<a href="${href}">${icon(ic, 20)}<span>${esc(label)}</span></a>`).join("")}
    <button id="sheet-theme">${icon(theme() === "dark" ? "sun" : "moon", 20)}<span>${theme() === "dark" ? "Tema clar" : "Tema fosc"}</span></button>
    <button id="sheet-out">${icon("logout", 20)}<span>Surt</span></button></div>`;
  sheet.showModal();
  sheet.onclick = (event) => {
    if (event.target === sheet || event.target.closest("a")) sheet.close();
    if (event.target.closest("#sheet-theme")) { toggleTheme(); sheet.close(); }
    if (event.target.closest("#sheet-out")) { sheet.close(); logout(); }
  };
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
  destroyCharts();
  const main = $("#main");
  main.cleanup?.();                   // stop the previous view's animation loops
  main.cleanup = null;
  const isAtlas = match.r.view === atlas.mapView;
  document.body.dataset.view = match.r.public ? "auth" : isAtlas ? "atlas" : "page";
  if (!savedRail) setRail(isAtlas || window.innerWidth < 1280 ? "collapsed" : "open");
  document.title = `${match.r.title} · WattPerWeather`;
  renderChrome(match);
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
