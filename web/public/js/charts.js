// Small chart kit: SVG line / column / scatter charts and HTML meters, rings and sparklines. No dependencies.
// Marks are thin, grids recessive, labels direct; every chart has a hover tooltip and a hidden data table for screen readers.
import { esc, fmt, fmtPeriod } from "./format.js";

const NS = "http://www.w3.org/2000/svg";
const observers = new Set();

export function destroyCharts() {
  observers.forEach((o) => o.disconnect());
  observers.clear();
  hideTip();
}

function svgNode(name, attrs = {}, parent) {
  const node = document.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  parent?.appendChild(node);
  return node;
}

// ------------------------------------------------------------------ tooltip (one for the whole page)
let tipNode;
function tipEl() {
  if (!tipNode) {
    tipNode = document.createElement("div");
    tipNode.className = "ctip";
    tipNode.setAttribute("role", "tooltip");
    document.body.appendChild(tipNode);
  }
  return tipNode;
}
export function showTip(html, x, y) {
  const el = tipEl();
  el.innerHTML = html;
  el.classList.add("on");
  const w = el.offsetWidth;
  const h = el.offsetHeight;
  let left = x + 14;
  let top = y + 14;
  if (left + w > window.innerWidth - 8) left = x - w - 14;
  if (top + h > window.innerHeight - 8) top = y - h - 14;
  el.style.transform = `translate(${Math.max(8, left)}px, ${Math.max(8, top)}px)`;
}
export function hideTip() { tipNode?.classList.remove("on"); }

// ------------------------------------------------------------------ helpers
function mount(el, draw) {
  let raf = 0;
  let lastWidth = -1;
  const run = () => {
    const width = Math.round(el.clientWidth);
    if (!width || width === lastWidth) return;
    lastWidth = width;
    draw(width);
  };
  const observer = new ResizeObserver(() => { cancelAnimationFrame(raf); raf = requestAnimationFrame(run); });
  observer.observe(el);
  observers.add(observer);
  run();
}

function niceTicks(min, max, count = 4) {
  if (max <= min) max = min + 1;
  const raw = (max - min) / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const norm = raw / mag;
  const step = ([1, 2, 2.5, 5, 10].find((s) => norm <= s) ?? 10) * mag;
  const lo = Math.floor(min / step + 1e-9) * step;
  const hi = Math.ceil(max / step - 1e-9) * step;
  const ticks = [];
  for (let v = lo; v <= hi + step / 2; v += step) ticks.push(Number(v.toPrecision(10)));
  return { ticks, lo, hi };
}

const toTime = (x) => (typeof x === "number" ? x : Date.parse(String(x).replace(" ", "T")));   // "2026-12-20 18:00:00+00:00" too
const tickText = (v) => fmt(v, Math.abs(v) < 10 && !Number.isInteger(v) ? 2 : 1);

/** Ordinary least squares: returns {slope, intercept} for [{x, y}]. */
export function regression(points) {
  const n = points.length;
  if (n < 3) return null;
  const mx = points.reduce((s, p) => s + p.x, 0) / n;
  const my = points.reduce((s, p) => s + p.y, 0) / n;
  let sxx = 0; let sxy = 0;
  points.forEach((p) => { sxx += (p.x - mx) ** 2; sxy += (p.x - mx) * (p.y - my); });
  if (!sxx) return null;
  const slope = sxy / sxx;
  return { slope, intercept: my - slope * mx };
}

function legendHtml(series) {
  return `<div class="clegend">${series.map((s) => `<span><i style="background:${s.color}"></i>${esc(s.name)}</span>`).join("")}</div>`;
}

function srTable(caption, head, rows) {
  return `<table class="sr-only"><caption>${esc(caption)}</caption><thead><tr>${head.map((h) => `<th>${esc(h)}</th>`).join("")}</tr></thead>
    <tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}

// ------------------------------------------------------------------ line chart
/**
 * series: [{name, color, points: [{x, y, forecast?}]}]. x is an ISO date or a number (a year).
 * Dashes and a shaded band mark the forecast; hovering anywhere shows every series at the nearest x.
 */
export function lineChart(el, { series, height = 220, unit = "", format = (v) => fmt(v, 1), xFormat, label = "" }) {
  const live = series.filter((s) => s.points.some((p) => p.y !== null && p.y !== undefined));
  if (!live.length) { el.innerHTML = '<p class="chart-empty">No hi ha dades en aquest període.</p>'; return; }
  const fx = xFormat || ((x) => fmtPeriod(x, { short: true }));
  const fxLong = xFormat || ((x) => fmtPeriod(x));

  mount(el, (W) => {
    const m = { t: unit ? 26 : 14, r: 14, b: 28, l: 46 };
    const iw = W - m.l - m.r;
    const ih = height - m.t - m.b;
    const all = live.flatMap((s) => s.points.filter((p) => p.y !== null && p.y !== undefined));
    const times = [...new Set(live.flatMap((s) => s.points.map((p) => toTime(p.x))))].sort((a, b) => a - b);
    const t0 = times[0];
    const t1 = times[times.length - 1];
    const yTop = Math.max(...all.map((p) => p.y));
    const yBottom = Math.min(0, ...all.map((p) => p.y));
    const { ticks, lo, hi } = niceTicks(yBottom, yTop > 0 ? yTop : 1, 4);
    const X = (t) => m.l + (t1 === t0 ? iw / 2 : ((t - t0) / (t1 - t0)) * iw);
    const Y = (v) => m.t + ih - ((v - lo) / (hi - lo)) * ih;

    el.innerHTML = `${live.length > 1 ? legendHtml(live) : ""}<div class="cwrap"></div>`;
    const wrap = el.querySelector(".cwrap");
    const svg = svgNode("svg", { class: "chart", viewBox: `0 0 ${W} ${height}`, width: W, height, role: "img",
      "aria-label": `${label || live[0].name}: ${live.length} sèrie(s), de ${format(Math.min(...all.map((p) => p.y)))} a ${format(yTop)} ${unit}` }, wrap);

    ticks.forEach((v) => {
      svgNode("line", { class: "grid", x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }, svg);
      const text = svgNode("text", { class: "tick", x: m.l - 8, y: Y(v) + 4, "text-anchor": "end" }, svg);
      text.textContent = tickText(v);
    });
    if (unit) { const u = svgNode("text", { class: "axis-unit", x: m.l - 8, y: 11, "text-anchor": "end" }, svg); u.textContent = unit; }

    const first = live[0].points;
    const count = Math.max(2, Math.min(first.length, Math.floor(iw / 96)));
    for (let i = 0; i < count; i += 1) {
      const p = first[Math.round((i * (first.length - 1)) / (count - 1))];
      const text = svgNode("text", { class: "tick", x: X(toTime(p.x)), y: height - 8,
        "text-anchor": i === 0 ? "start" : i === count - 1 ? "end" : "middle" }, svg);
      text.textContent = fx(p.x);
    }

    const forecastStart = first.find((p) => p.forecast);
    if (forecastStart) {
      const x = X(toTime(forecastStart.x));
      svgNode("rect", { class: "forecast-band", x, y: m.t, width: Math.max(0, W - m.r - x), height: ih }, svg);
      const text = svgNode("text", { class: "band-label", x: W - m.r - 6, y: m.t + 13, "text-anchor": "end" }, svg);
      text.textContent = "previsió";
    }

    live.forEach((s) => {
      const real = []; const fore = [];
      s.points.forEach((p, i) => {
        if (p.y === null || p.y === undefined) return;
        const target = p.forecast ? fore : real;
        if (p.forecast && !fore.length && real.length && s.points[i - 1]?.y != null) fore.push(real[real.length - 1]);
        target.push([X(toTime(p.x)), Y(p.y)]);
      });
      const d = (pts) => pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`).join("");
      if (live.length === 1 && real.length > 1) {
        svgNode("path", { class: "area", d: `${d(real)}L${real[real.length - 1][0].toFixed(1)} ${Y(0)}L${real[0][0].toFixed(1)} ${Y(0)}Z`, fill: s.color }, svg);
      }
      if (real.length) svgNode("path", { class: "line", d: d(real), stroke: s.color }, svg);
      if (fore.length > 1) svgNode("path", { class: "line dashed", d: d(fore), stroke: s.color }, svg);
    });
    svgNode("line", { class: "axis", x1: m.l, x2: W - m.r, y1: Y(Math.max(0, lo)), y2: Y(Math.max(0, lo)) }, svg);

    // hover: crosshair + one dot per series at the nearest x
    const cross = svgNode("line", { class: "crosshair", y1: m.t, y2: m.t + ih, opacity: 0 }, svg);
    const dots = live.map((s) => svgNode("circle", { class: "dot", r: 4.5, fill: s.color, opacity: 0 }, svg));
    const hit = svgNode("rect", { x: m.l, y: m.t, width: iw, height: ih, fill: "transparent" }, svg);
    hit.addEventListener("pointermove", (event) => {
      const box = svg.getBoundingClientRect();
      const t = t0 + ((event.clientX - box.left - m.l) / iw) * (t1 - t0);
      const nearest = times.reduce((a, b) => (Math.abs(b - t) < Math.abs(a - t) ? b : a));
      cross.setAttribute("x1", X(nearest)); cross.setAttribute("x2", X(nearest)); cross.setAttribute("opacity", 1);
      const rows = [];
      let forecast = false;
      live.forEach((s, i) => {
        const p = s.points.find((q) => toTime(q.x) === nearest);
        if (p && p.y !== null && p.y !== undefined) {
          dots[i].setAttribute("cx", X(nearest)); dots[i].setAttribute("cy", Y(p.y)); dots[i].setAttribute("opacity", 1);
          rows.push(`<div class="trow"><i style="background:${s.color}"></i><span>${esc(s.name)}</span><b>${format(p.y)} ${esc(unit)}</b></div>`);
          forecast ||= Boolean(p.forecast);
        } else dots[i].setAttribute("opacity", 0);
      });
      const sample = live[0].points.find((q) => toTime(q.x) === nearest) || live.flatMap((s) => s.points).find((q) => toTime(q.x) === nearest);
      showTip(`<div class="thead">${esc(fxLong(sample.x))}${forecast ? ' <em>previsió</em>' : ""}</div>${rows.join("")}`, event.clientX, event.clientY);
    });
    hit.addEventListener("pointerleave", () => {
      cross.setAttribute("opacity", 0); dots.forEach((d) => d.setAttribute("opacity", 0)); hideTip();
    });
    wrap.insertAdjacentHTML("beforeend", srTable(label || live[0].name, ["Període", ...live.map((s) => s.name)],
      times.map((t) => [fxLong(live.flatMap((s) => s.points).find((q) => toTime(q.x) === t).x), ...live.map((s) => {
        const p = s.points.find((q) => toTime(q.x) === t);
        return p && p.y != null ? `${format(p.y)} ${unit}` : "–";
      })])));
  });
}

// ------------------------------------------------------------------ column chart
/** data: [{x, y, color?}] with categorical x (years, hours). Labels on top for up to 12 bars, tooltip on all. */
export function columnChart(el, { data, height = 200, color = "#2d7dd2", unit = "", format = (v) => fmt(v, 1), xFormat = (x) => x, label = "" }) {
  if (!data.length) { el.innerHTML = '<p class="chart-empty">No hi ha dades en aquest període.</p>'; return; }
  mount(el, (W) => {
    const m = { t: unit ? 28 : 18, r: 10, b: 26, l: 44 };
    const iw = W - m.l - m.r;
    const ih = height - m.t - m.b;
    const top = Math.max(...data.map((d) => d.y), 0);
    const { ticks, hi } = niceTicks(0, top > 0 ? top : 1, 3);
    const Y = (v) => m.t + ih - (v / hi) * ih;
    const band = iw / data.length;
    const bw = Math.min(40, band * 0.64);
    el.innerHTML = '<div class="cwrap"></div>';
    const wrap = el.firstElementChild;
    const svg = svgNode("svg", { class: "chart", viewBox: `0 0 ${W} ${height}`, width: W, height, role: "img",
      "aria-label": `${label}: ${data.length} barres, màxim ${format(top)} ${unit}` }, wrap);
    ticks.forEach((v) => {
      svgNode("line", { class: "grid", x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }, svg);
      svgNode("text", { class: "tick", x: m.l - 8, y: Y(v) + 4, "text-anchor": "end" }, svg).textContent = tickText(v);
    });
    if (unit) svgNode("text", { class: "axis-unit", x: m.l - 8, y: 11, "text-anchor": "end" }, svg).textContent = unit;
    const step = Math.ceil(data.length / Math.max(2, Math.floor(iw / 54)));
    data.forEach((d, i) => {
      const cx = m.l + band * i + band / 2;
      const h = Math.max(d.y > 0 ? 1.5 : 0, (d.y / hi) * ih);
      const r = Math.min(4, bw / 2, h);
      const x = cx - bw / 2;
      const y = m.t + ih - h;
      const column = svgNode("g", { class: "col" }, svg);
      svgNode("rect", { class: "col-hover", x: cx - band / 2, y: m.t, width: band, height: ih }, column);
      svgNode("path", { class: "col-bar", fill: d.color || color,
        d: `M${x} ${y + h}V${y + r}Q${x} ${y} ${x + r} ${y}H${x + bw - r}Q${x + bw} ${y} ${x + bw} ${y + r}V${y + h}Z` }, column);
      if (data.length <= 12 && d.y > 0) svgNode("text", { class: "bar-label", x: cx, y: y - 5, "text-anchor": "middle" }, column).textContent = format(d.y);
      if (i % step === 0) svgNode("text", { class: "tick", x: cx, y: height - 8, "text-anchor": "middle" }, svg).textContent = xFormat(d.x);
      column.addEventListener("pointermove", (event) => showTip(`<div class="thead">${esc(xFormat(d.x))}</div><div class="trow"><i style="background:${d.color || color}"></i><span>${esc(label || "Valor")}</span><b>${format(d.y)} ${esc(unit)}</b></div>`, event.clientX, event.clientY));
      column.addEventListener("pointerleave", hideTip);
    });
    svgNode("line", { class: "axis", x1: m.l, x2: W - m.r, y1: Y(0), y2: Y(0) }, svg);
    wrap.insertAdjacentHTML("beforeend", srTable(label, ["Període", unit || "Valor"], data.map((d) => [xFormat(d.x), format(d.y)])));
  });
}

// ------------------------------------------------------------------ scatter chart
/**
 * points: [{x, y, r?, name, code?, color?}]. zone: {x0, x1, y0, y1, label} shades the area worth looking at.
 * labelIf(point) picks the points that get a name; labels avoid each other. trend draws the least-squares line.
 */
export function scatterChart(el, {
  points, xLabel, yLabel, xDomain, yDomain, height = 420, color = "#2d7dd2", zone, trend = false,
  labelIf = () => false, tooltip, onSelect, xFormat = (v) => fmt(v, 2), yFormat = (v) => fmt(v, 2),
}) {
  if (!points.length) { el.innerHTML = '<p class="chart-empty">No hi ha dades en aquest període.</p>'; return; }
  mount(el, (W) => {
    const m = { t: 14, r: 18, b: 48, l: 58 };
    const iw = W - m.l - m.r;
    const ih = height - m.t - m.b;
    const xs = points.map((p) => p.x); const ys = points.map((p) => p.y);
    const xt = niceTicks(...(xDomain || [Math.min(0, ...xs), Math.max(...xs)]), 5);
    const yt = niceTicks(...(yDomain || [Math.min(0, ...ys), Math.max(...ys)]), 5);
    const X = (v) => m.l + ((v - xt.lo) / (xt.hi - xt.lo)) * iw;
    const Y = (v) => m.t + ih - ((v - yt.lo) / (yt.hi - yt.lo)) * ih;
    el.innerHTML = '<div class="cwrap"></div>';
    const svg = svgNode("svg", { class: "chart", viewBox: `0 0 ${W} ${height}`, width: W, height, role: "group",
      "aria-label": `Gràfic de dispersió: ${yLabel} segons ${xLabel}, ${points.length} punts` }, el.firstElementChild);

    if (zone) {
      const x0 = X(zone.x0); const x1 = X(zone.x1); const y0 = Y(zone.y1); const y1 = Y(zone.y0);
      svgNode("rect", { class: "zone", x: x0, y: y0, width: x1 - x0, height: y1 - y0 }, svg);
      svgNode("text", { class: "zone-label", x: x1 - 8, y: y1 - 8, "text-anchor": "end" }, svg).textContent = zone.label;
    }
    yt.ticks.forEach((v) => {
      svgNode("line", { class: "grid", x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }, svg);
      svgNode("text", { class: "tick", x: m.l - 8, y: Y(v) + 4, "text-anchor": "end" }, svg).textContent = yFormat(v);
    });
    xt.ticks.forEach((v) => {
      svgNode("line", { class: "grid v", x1: X(v), x2: X(v), y1: m.t, y2: m.t + ih }, svg);
      svgNode("text", { class: "tick", x: X(v), y: m.t + ih + 17, "text-anchor": "middle" }, svg).textContent = xFormat(v);
    });
    svgNode("text", { class: "axis-title", x: m.l + iw / 2, y: height - 6, "text-anchor": "middle" }, svg).textContent = xLabel;
    const yTitle = svgNode("text", { class: "axis-title", transform: `translate(14 ${m.t + ih / 2}) rotate(-90)`, "text-anchor": "middle" }, svg);
    yTitle.textContent = yLabel;
    svgNode("line", { class: "axis", x1: m.l, x2: W - m.r, y1: m.t + ih, y2: m.t + ih }, svg);

    if (trend) {
      const fit = regression(points);
      if (fit) {
        const xa = Math.max(xt.lo, Math.min(...xs)); const xb = Math.min(xt.hi, Math.max(...xs));
        const clampY = (v) => Math.max(yt.lo, Math.min(yt.hi, v));
        svgNode("line", { class: "trend", x1: X(xa), y1: Y(clampY(fit.intercept + fit.slope * xa)), x2: X(xb), y2: Y(clampY(fit.intercept + fit.slope * xb)) }, svg);
      }
    }

    const placed = [];
    const dotLayer = svgNode("g", {}, svg);
    const labelLayer = svgNode("g", { class: "point-labels" }, svg);
    const ordered = points.slice().sort((a, b) => (b.r || 6) - (a.r || 6));
    ordered.forEach((p) => {
      const cx = X(p.x); const cy = Y(p.y); const r = p.r || 6;
      const g = svgNode("g", { class: "pt", tabindex: onSelect ? 0 : -1, role: onSelect ? "link" : "img", "aria-label": p.name }, dotLayer);
      svgNode("circle", { class: "pt-hit", cx, cy, r: r + 7 }, g);
      svgNode("circle", { class: "pt-dot", cx, cy, r, fill: p.color || color }, g);
      g.addEventListener("pointermove", (event) => showTip(tooltip ? tooltip(p) : `<div class="thead">${esc(p.name)}</div>`, event.clientX, event.clientY));
      g.addEventListener("pointerleave", hideTip);
      g.addEventListener("focus", () => { const b = g.getBoundingClientRect(); showTip(tooltip ? tooltip(p) : esc(p.name), b.right, b.top); });
      g.addEventListener("blur", hideTip);
      if (onSelect) {
        g.addEventListener("click", () => onSelect(p));
        g.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); onSelect(p); } });
      }
    });
    points.filter(labelIf).sort((a, b) => (b.r || 6) - (a.r || 6)).forEach((p) => {
      const cx = X(p.x); const cy = Y(p.y); const r = p.r || 6;
      const w = p.name.length * 6.4 + 6;
      const spots = [[cx + r + 5, cy + 4, "start"], [cx - r - 5, cy + 4, "end"], [cx, cy - r - 6, "middle"], [cx, cy + r + 14, "middle"]];
      for (const [tx, ty, anchor] of spots) {
        const left = anchor === "start" ? tx : anchor === "end" ? tx - w : tx - w / 2;
        const box = [left, ty - 11, left + w, ty + 3];
        const inside = box[0] >= 2 && box[2] <= W - 2 && box[1] >= 2 && box[3] <= height - m.b + 6;
        if (inside && !placed.some((q) => box[0] < q[2] && box[2] > q[0] && box[1] < q[3] && box[3] > q[1])) {
          placed.push(box);
          svgNode("text", { class: "point-label", x: tx, y: ty, "text-anchor": anchor }, labelLayer).textContent = p.name;
          break;
        }
      }
    });
  });
}

// ------------------------------------------------------------------ HTML pieces (return strings)
/** Horizontal meter 0..max. `marker` draws a tick (for example the Catalan average). */
export function meter(value, { color = "var(--ink)", marker = null, max = 1 } = {}) {
  const pct = (v) => `${Math.max(0, Math.min(100, (v / max) * 100)).toFixed(1)}%`;
  return `<span class="meter" role="img" aria-label="${fmt(value, 2)} de ${fmt(max, 2)}"><i style="--v:${pct(value ?? 0)};--c:${color}"></i>${marker !== null && marker !== undefined ? `<b class="meter-mark" style="--m:${pct(marker)}"></b>` : ""}</span>`;
}

/** Ring gauge 0..1 with the value in the middle. */
export function ring(value, { color = "var(--ink)", size = 76, text } = {}) {
  const r = size / 2 - 6;
  const c = 2 * Math.PI * r;
  const v = value === null || value === undefined ? 0 : Math.max(0, Math.min(1, value));
  return `<span class="ring" style="width:${size}px;height:${size}px" role="img" aria-label="${text ?? fmt(value, 2)} sobre 1">
    <svg viewBox="0 0 ${size} ${size}" width="${size}" height="${size}"><circle class="ring-track" cx="${size / 2}" cy="${size / 2}" r="${r}"/>
    <circle class="ring-arc" cx="${size / 2}" cy="${size / 2}" r="${r}" stroke="${color}" stroke-dasharray="${(c * v).toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 ${size / 2} ${size / 2})"/></svg>
    <b>${text ?? fmt(value, 2)}</b></span>`;
}

/** Tiny line for table cells. */
export function spark(values, { color = "var(--ink)", w = 96, h = 26 } = {}) {
  const v = values.filter((x) => x !== null && x !== undefined);
  if (v.length < 2) return "";
  const lo = Math.min(...v); const hi = Math.max(...v);
  const pts = v.map((y, i) => `${((i / (v.length - 1)) * (w - 4) + 2).toFixed(1)},${(h - 3 - ((y - lo) / (hi - lo || 1)) * (h - 6)).toFixed(1)}`);
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" aria-hidden="true"><polyline points="${pts.join(" ")}" stroke="${color}"/><circle cx="${pts[pts.length - 1].split(",")[0]}" cy="${pts[pts.length - 1].split(",")[1]}" r="2.4" fill="${color}"/></svg>`;
}

/** One bar split into parts, with a legend: parts [{label, value, color}]. */
export function stackBar(parts) {
  const total = parts.reduce((s, p) => s + p.value, 0) || 1;
  return `<div class="stackbar"><div class="stackbar-track" role="img" aria-label="${esc(parts.map((p) => `${p.label} ${fmt((p.value / total) * 100, 0)} %`).join(", "))}">
    ${parts.map((p) => `<i style="flex:${p.value};background:${p.color}" title="${esc(p.label)}"></i>`).join("")}</div>
    <div class="stackbar-legend">${parts.map((p) => `<span><i style="background:${p.color}"></i>${esc(p.label)} <b>${fmt((p.value / total) * 100, 0)} %</b></span>`).join("")}</div></div>`;
}
