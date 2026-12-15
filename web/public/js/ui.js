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

// Sequential single-hue ramp (blue 100 -> 700) for magnitudes 0-1; grey = no data.
export const RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];
export const NO_DATA = "#d9dde3";
export const SERIES = ["#257de0", "#f47230", "#00b894"];

export function rampColor(value) {
  if (value === null || value === undefined) return NO_DATA;
  const index = Math.min(RAMP.length - 1, Math.floor(Math.max(0, Math.min(1, value)) * RAMP.length));
  return RAMP[index];
}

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

Chart.defaults.font.family = getComputedStyle(document.documentElement).fontFamily;
Chart.defaults.color = "#666666";
Chart.defaults.borderColor = "#eceef2";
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
