// Small UI helpers shared by every view: escaping, formatting, loaders, tables, charts. Catalan texts.
import { icon } from "./icons.js";
import { loaderHtml } from "./brand.js";

export const $ = (selector, root = document) => root.querySelector(selector);

export function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

export function fmt(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return Number(value).toLocaleString("ca-ES", { maximumFractionDigits: digits, minimumFractionDigits: 0 });
}

export function fmtDate(iso) {
  if (!iso) return "–";
  return new Date(iso).toLocaleString("ca-ES", { dateStyle: "medium", timeStyle: "short" });
}

export const loading = (text = "Carregant dades…") => loaderHtml(text);

// ----------------------------------------------------------------- toasts (they slide in and out)
export function toast(message, ms = 3500, tone = "") {
  const el = $("#toast");
  clearTimeout(toast.timer);
  el.textContent = message;
  el.dataset.tone = tone;
  el.hidden = false;
  requestAnimationFrame(() => el.classList.add("show"));
  toast.timer = setTimeout(() => {
    el.classList.remove("show");
    toast.timer = setTimeout(() => { el.hidden = true; }, 260);
  }, ms);
}

export function showError(error, target) {
  const message = `${error.message}${error.requestId ? ` (petició ${error.requestId.slice(0, 8)})` : ""}`;
  if (target) target.innerHTML = `<p class="error-text">${icon("alert", 16)}<span>${esc(message)}</span></p>`;
  else toast(message, 6000, "error");
}

// Notes and warnings of the API are in English; the web shows them in Catalan.
const NOTES = {
  "Weather is sampled at one representative point per county (ERA5 reanalysis for the past, forecast model for the last days and the next week).":
    "El temps es mesura en un punt representatiu de cada comarca (reanàlisi ERA5 pel passat i model de previsió pels darrers dies i la setmana vinent).",
  "River discharge comes from the GloFAS model (5 km grid); the county value is the largest flow among several sampling points, as a proxy for its main river.":
    "El cabal dels rius ve del model GloFAS (malla de 5 km); el valor de la comarca és el cabal més gran de diversos punts, com a aproximació del seu riu principal.",
  "Hydropower capacity comes from the register of production plants, which ends in 2023.":
    "La potència hidroelèctrica ve del registre de centrals de producció, que s'acaba el 2023.",
  "Solar capacity = self-consumption register + solar plants in service; large plants built after 2023 outside these datasets may be missing, so solar figures can be slightly low.":
    "Potència solar = registre d'autoconsum + plantes solars en servei; les plantes grans posteriors al 2023 poden faltar, així que la xifra solar pot sortir una mica baixa.",
  "Self-consumption powers above the plausible maximum of their use (100 kW for homes, 1 MW otherwise) are treated as unit errors and imputed with the mean plausible power of that use.":
    "Les potències d'autoconsum per sobre del màxim plausible (100 kW a les llars, 1 MW la resta) es tracten com a errors d'unitats i s'imputen amb la potència plausible mitjana.",
};
const PATTERNS = [
  [/^(.+): never ingested successfully$/, (m) => `${m[1]}: encara no s'ha carregat cap vegada amb èxit`],
  [/^(.+): data is ([\d.]+) h old \(source may be down\); serving stored data$/, (m) => `${m[1]}: les dades tenen ${m[2]} h (la font pot estar caiguda); es mostren les dades desades`],
  [/^(.+): no data for (\d+) counties in the period: (.+)$/, (m) => `${m[1]}: sense dades per a ${m[2]} comarques en el període: ${m[3]}`],
  [/^(.+): less than 90 % of the days for counties (.+)$/, (m) => `${m[1]}: menys del 90 % dels dies per a les comarques ${m[2]}`],
  [/^(.+): data starts on (.+), after the requested start (.+)$/, (m) => `${m[1]}: les dades comencen el ${m[2]}, després de l'inici demanat (${m[3]})`],
  [/^(.+): data ends on (.+), before the requested end (.+)$/, (m) => `${m[1]}: les dades acaben el ${m[2]}, abans del final demanat (${m[3]})`],
  [/^installations: no ICAEN data stored yet; installed capacity is reported as 0$/, () => "instal·lacions: encara no hi ha dades de l'ICAEN; la potència instal·lada es mostra com a 0"],
];
export function ca(text) {
  if (NOTES[text]) return NOTES[text];
  for (const [re, fn] of PATTERNS) { const m = text.match(re); if (m) return fn(m); }
  return text;
}

export function qualityBox(quality) {
  if (!quality) return "";
  const names = { openmeteo: "Open-Meteo", icaen: "ICAEN" };
  const sources = Object.entries(quality.sources || {}).map(([name, s]) => {
    const cls = !s.last_successful_run ? "bad" : s.stale ? "warn" : "good";
    const age = s.age_hours === null ? "mai carregada" : `actualitzada fa ${fmt(s.age_hours, 1)} h`;
    return `<span class="badge ${cls}">${esc(names[name] || name)}: ${esc(age)}</span>`;
  }).join(" ");
  const warnings = (quality.warnings || []).map((w) => `<li>${esc(ca(w))}</li>`).join("");
  const notes = (quality.notes || []).map((n) => `<li>${esc(ca(n))}</li>`).join("");
  return `<div class="quality card">
    <div class="row">${quality.complete ? '<span class="badge good">Dades completes</span>' : '<span class="badge warn">Dades incompletes</span>'} ${sources}</div>
    ${warnings ? `<ul>${warnings}</ul>` : ""}
    <details><summary class="muted small">Sobre les dades</summary><ul class="muted">${notes}</ul></details>
  </div>`;
}

export function scoreBar(value) {
  if (value === null || value === undefined) return '<span class="muted">sense dades</span>';
  return `<span class="bar-cell">${fmt(value, 2)}<span class="bar" style="width:${Math.round(value * 60)}px"></span></span>`;
}

export const SERIES = ["#2d7dd2", "#f2a619", "#12a38a"];
export const TECH_COLOUR = { solar: "#f2a619", wind: "#12a38a", hydro: "#2d7dd2" };
export const TECH_NAME = { all: "Totes", solar: "Solar", wind: "Eòlica", hydro: "Minihidràulica" };

export function pager(pagination, onPage) {
  const wrap = document.createElement("div");
  wrap.className = "pager";
  if (!pagination || pagination.pages <= 1) return wrap;
  wrap.innerHTML = `<button ${pagination.page <= 1 ? "disabled" : ""} data-p="${pagination.page - 1}">${icon("chevron", 14).replace("<svg", '<svg style="transform:rotate(180deg)"')} Anterior</button>
    <span>Pàgina ${pagination.page} de ${pagination.pages} · ${pagination.total} files</span>
    <button ${pagination.page >= pagination.pages ? "disabled" : ""} data-p="${pagination.page + 1}">Següent ${icon("chevron", 14)}</button>`;
  wrap.addEventListener("click", (e) => { const b = e.target.closest("button[data-p]"); if (b) onPage(Number(b.dataset.p)); });
  return wrap;
}

// ------------------------------------------------------------------ charts
const charts = new Set();

export function destroyCharts() {
  charts.forEach((c) => c.destroy());
  charts.clear();
}

Chart.defaults.font.family = getComputedStyle(document.documentElement).getPropertyValue("--font-ui") || "system-ui";
Chart.defaults.color = "#435560";
Chart.defaults.borderColor = "rgba(20, 35, 44, .08)";
Chart.defaults.maintainAspectRatio = false;
Chart.defaults.plugins.legend.labels.boxWidth = 12;
Chart.defaults.plugins.tooltip.mode = "index";
Chart.defaults.plugins.tooltip.intersect = false;
Chart.defaults.elements.line.borderWidth = 2;
Chart.defaults.elements.point.radius = 0;
Chart.defaults.elements.point.hoverRadius = 5;
Chart.defaults.elements.bar.borderRadius = 4;

export function chart(canvas, config) {
  const instance = new Chart(canvas, config);
  charts.add(instance);
  return instance;
}
