// Small UI helpers shared by every view: escaping, formatting, tables, charts.

export const $ = (selector, root = document) => root.querySelector(selector);

export function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

export function fmt(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return Number(value).toLocaleString("en-GB", { maximumFractionDigits: digits, minimumFractionDigits: 0 });
}

export function fmtDate(iso) {
  if (!iso) return "–";
  return new Date(iso).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });
}

export function toast(message, ms = 3500) {
  const el = $("#toast");
  el.textContent = message;
  el.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { el.hidden = true; }, ms);
}

export function showError(error, target) {
  const message = `${error.message}${error.requestId ? ` (request ${error.requestId.slice(0, 8)})` : ""}`;
  if (target) target.innerHTML = `<p class="error-text">${esc(message)}</p>`;
  else toast(message, 6000);
}

// Series colours of the charts: Aigua blue, Sol amber, Vent green-teal.
export const SERIES = ["#2d7dd2", "#f2a619", "#12a38a"];
export const TECH_COLOUR = { solar: "#f2a619", wind: "#12a38a", hydro: "#2d7dd2" };

export function scoreBar(value) {
  if (value === null || value === undefined) return '<span class="muted">no data</span>';
  return `<span class="bar-cell">${fmt(value, 2)}<span class="bar" style="width:${Math.round(value * 60)}px"></span></span>`;
}

export function qualityBox(quality) {
  if (!quality) return "";
  const sources = Object.entries(quality.sources || {}).map(([name, s]) => {
    const cls = !s.last_successful_run ? "bad" : s.stale ? "warn" : "good";
    const age = s.age_hours === null ? "never ingested" : `updated ${fmt(s.age_hours, 1)} h ago`;
    return `<span class="badge ${cls}">${esc(name)}: ${esc(age)}</span>`;
  }).join(" ");
  const warnings = (quality.warnings || []).map((w) => `<li>${esc(w)}</li>`).join("");
  const notes = (quality.notes || []).map((n) => `<li>${esc(n)}</li>`).join("");
  return `<div class="quality card">
    <div class="row">${quality.complete ? '<span class="badge good">Data complete</span>' : '<span class="badge warn">Data incomplete</span>'} ${sources}</div>
    ${warnings ? `<ul>${warnings}</ul>` : ""}
    <details><summary class="muted small">About the data</summary><ul class="muted">${notes}</ul></details>
  </div>`;
}

export function pager(pagination, onPage) {
  const wrap = document.createElement("div");
  wrap.className = "pager";
  if (!pagination || pagination.pages <= 1) return wrap;
  wrap.innerHTML = `<button ${pagination.page <= 1 ? "disabled" : ""} data-p="${pagination.page - 1}">‹ Prev</button>
    <span>Page ${pagination.page} of ${pagination.pages} · ${pagination.total} rows</span>
    <button ${pagination.page >= pagination.pages ? "disabled" : ""} data-p="${pagination.page + 1}">Next ›</button>`;
  wrap.addEventListener("click", (e) => { if (e.target.dataset.p) onPage(Number(e.target.dataset.p)); });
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
