// Formatting and escaping helpers shared by the views and the charts (Catalan locale).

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

/** "2026-03-01" -> "març 2026" (month granularity) or "2026" for a plain year. */
export function fmtPeriod(x, { short = false } = {}) {
  if (typeof x === "number" || /^\d{4}$/.test(String(x))) return String(x);
  const date = new Date(x);
  if (Number.isNaN(date.getTime())) return String(x);
  return date.toLocaleDateString("ca-ES", { month: short ? "short" : "long", year: short ? "2-digit" : "numeric" });
}

export const ordinal = (n) => `${n}${n === 1 ? "r" : n === 2 ? "n" : n === 3 ? "r" : n === 4 ? "t" : "è"}`;
