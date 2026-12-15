// The Catalonia diorama: 43 extruded counties on a sea-and-land table, drawn in SVG,
// with a draggable / zoomable camera. Used by the atlas (interactive) and the login (ambient).
import {
  NO_DATA_COLOUR, SLAB, WORLD, easeInOutCubic, easeOutExpo, iso, prepare, rampColour, shade, sidePaths, topPath,
} from "./iso.js";

const NS = "http://www.w3.org/2000/svg";

function node(name, attrs = {}, parent) {
  const element = document.createElementNS(NS, name);
  Object.entries(attrs).forEach(([key, value]) => element.setAttribute(key, value));
  parent?.appendChild(element);
  return element;
}

const BASE_H = 20;        // every county is at least this tall
const RANGE_H = 250;      // extra height for a value of 1
const NO_DATA_H = 8;
const LAND_H = 12;

// Rough coast of Gulf of Lion and the Valencian coast, to place the neighbouring land (lon, lat).
const NEIGHBOUR_COAST = [
  [4.45, 43.6], [3.9, 43.45], [3.45, 43.25], [3.1, 43.05], [3.03, 42.75], [3.17, 42.43], [3.05, 42.2],
  [2.95, 41.95], [2.75, 41.7], [2.2, 41.35], [1.6, 41.2], [1.2, 41.08], [0.95, 40.95], [0.7, 40.55],
  [0.4, 40.35], [0.0, 39.95], [-0.5, 39.7],
];

// ----------------------------------------------------------------- glyphs
const GLYPHS = {
  solar: () => `
    <ellipse cx="0" cy="3" rx="26" ry="9" class="g-shadow"/>
    ${[-17, 0, 17].map((dx, i) => `<g transform="translate(${dx} ${-i * 0})">
      <path d="M0 4V-3" class="g-post"/>
      <path d="M-11 -6L0 -12L11 -6L0 0Z" class="g-panel"/>
      <path d="M-11 -6L0 0L11 -6" class="g-panel-edge"/></g>`).join("")}`,
  wind: () => `
    <ellipse cx="0" cy="3" rx="14" ry="5" class="g-shadow"/>
    <path d="M-2.2 2L-1 -38H1L2.2 2Z" class="g-tower"/>
    <g transform="translate(0 -38) scale(.82 1)"><g class="g-blades">
      <path d="M0 0L-1.6 -17L0 -21L1.6 -17Z"/>
      <path d="M0 0L-1.6 -17L0 -21L1.6 -17Z" transform="rotate(120)"/>
      <path d="M0 0L-1.6 -17L0 -21L1.6 -17Z" transform="rotate(240)"/></g>
      <circle r="2.6" class="g-hub"/></g>`,
  hydro: () => `
    <ellipse cx="0" cy="4" rx="24" ry="8" class="g-shadow"/>
    <path d="M-20 -2L0 -12L20 -2L0 8Z" class="g-water"/>
    <path d="M-20 -2V3L0 13V8Z" class="g-water-side"/><path d="M20 -2V3L0 13V8Z" class="g-water-side b"/>
    <path d="M-10 -2Q-5 -6 0 -2T10 -2" class="g-wave"/><path d="M-6 3Q-1 -1 4 3T14 3" class="g-wave"/>`,
};

function patterns(defs) {
  const make = (id, w, h, body, attrs = {}) => {
    const pattern = node("pattern", { id, width: w, height: h, patternUnits: "userSpaceOnUse", ...attrs }, defs);
    pattern.innerHTML = body;
  };
  make("pt-solar", 16, 9, '<path d="M8 0L16 4.5L8 9L0 4.5Z" fill="none" stroke="#fff" stroke-opacity=".38" stroke-width="1"/>');
  make("pt-wind", 28, 12, '<path d="M0 6Q7 0 14 6T28 6" fill="none" stroke="#fff" stroke-opacity=".34" stroke-width="1.2"/>');
  make("pt-hydro", 22, 10, '<path d="M0 7Q5.5 2 11 7T22 7" fill="none" stroke="#fff" stroke-opacity=".4" stroke-width="1.2"/>');
  make("pt-all", 14, 8, '<circle cx="7" cy="4" r="1.1" fill="#fff" fill-opacity=".4"/>');
  make("pt-land", 18, 10, '<path d="M0 10L18 0" stroke="#6F8F74" stroke-opacity=".22" stroke-width="1"/><path d="M0 0L18 10" stroke="#6F8F74" stroke-opacity=".12" stroke-width="1"/>');
  make("pt-nodata", 8, 8, '<path d="M-1 1L1 -1M0 8L8 0M7 9L9 7" stroke="#8A9893" stroke-opacity=".5" stroke-width="1.2"/>');
}

// ------------------------------------------------------------------ scene
export function createScene(host, geojson, { interactive = true, ambient = false, background = true } = {}) {
  host.classList.add("scene-host");
  const svg = node("svg", { class: "scene", width: "100%", height: "100%", role: "img",
    "aria-label": "Isometric map of the 43 counties of Catalonia" }, host);
  const defs = node("defs", {}, svg);
  patterns(defs);

  const camGroup = node("g", { class: "cam" }, svg);
  const cloudGroup = node("g", { class: "clouds" }, svg);

  // --- table: sea, waves, neighbouring land
  const world = node("g", { class: "world" }, camGroup);
  const slabTop = [[SLAB.x0, SLAB.y0], [SLAB.x1, SLAB.y0], [SLAB.x1, SLAB.y1], [SLAB.x0, SLAB.y1]];
  const ringPath = (pts, z) => `${pts.map(([x, y], i) => `${i ? "L" : "M"}${iso(x, y, z).map((v) => v.toFixed(1)).join(" ")}`).join("")}Z`;
  node("path", { class: "slab-side a", d: `${ringPath([[SLAB.x0, SLAB.y1], [SLAB.x1, SLAB.y1]], 0).replace("Z", "")}L${iso(SLAB.x1, SLAB.y1, -SLAB.depth).map((v) => v.toFixed(1)).join(" ")}L${iso(SLAB.x0, SLAB.y1, -SLAB.depth).map((v) => v.toFixed(1)).join(" ")}Z` }, world);
  node("path", { class: "slab-side b", d: `${ringPath([[SLAB.x1, SLAB.y1], [SLAB.x1, SLAB.y0]], 0).replace("Z", "")}L${iso(SLAB.x1, SLAB.y0, -SLAB.depth).map((v) => v.toFixed(1)).join(" ")}L${iso(SLAB.x1, SLAB.y1, -SLAB.depth).map((v) => v.toFixed(1)).join(" ")}Z` }, world);
  node("path", { class: "sea", d: ringPath(slabTop, 0) }, world);

  const waves = node("g", { class: "waves" }, world);
  let seed = 7;
  const rand = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let i = 0; i < 110; i += 1) {
    const x = SLAB.x0 + rand() * (SLAB.x1 - SLAB.x0);
    const y = SLAB.y0 + rand() * (SLAB.y1 - SLAB.y0);
    const len = 70 + rand() * 90;
    const [x1, y1] = iso(x, y);
    const [x2, y2] = iso(x + len, y);
    const path = node("path", { class: "wave", d: `M${x1.toFixed(1)} ${y1.toFixed(1)}Q${((x1 + x2) / 2).toFixed(1)} ${(y1 - 7).toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}` }, waves);
    path.style.animationDelay = `${(-rand() * 6).toFixed(2)}s`;
  }

  const landPts = [[SLAB.x0, SLAB.y0], [SLAB.x1, SLAB.y0]];
  // coast points converted with the same plane projection as the counties
  const probe = prepare({ properties: {}, geometry: { type: "Polygon", coordinates: [[...NEIGHBOUR_COAST, NEIGHBOUR_COAST[0]]] } });
  landPts.push(...probe.rings[0].pts, [SLAB.x0, SLAB.y1]);
  const landRing = [{ pts: landPts, hole: false, sign: Math.sign(landPts.reduce((s, p, i) => s + p[0] * landPts[(i + 1) % landPts.length][1] - landPts[(i + 1) % landPts.length][0] * p[1], 0)) || 1 }];
  const [landA, landB] = sidePaths(landRing, LAND_H);
  node("path", { class: "land-side a", d: landA }, world);
  node("path", { class: "land-side b", d: landB }, world);
  node("path", { class: "land", d: topPath(landRing, LAND_H) }, world);
  node("path", { class: "land-tex", d: topPath(landRing, LAND_H) }, world);

  // --- counties
  const layer = node("g", { class: "counties" }, world);
  const counties = geojson.features.map(prepare).sort((a, b) => a.depth - b.depth);
  const depthMin = counties[0].depth;
  const depthSpan = counties[counties.length - 1].depth - depthMin;
  const state = { tech: "all", selected: null, hover: null, ambient, listeners: { select: [], hover: [], camera: [], update: [] } };

  counties.forEach((county) => {
    county.group = node("g", { class: "county", "data-code": county.code, tabindex: interactive ? "0" : "-1",
      role: "button", "aria-label": county.name }, layer);
    county.sideA = node("path", { class: "side" }, county.group);
    county.sideB = node("path", { class: "side" }, county.group);
    county.top = node("path", { class: "top" }, county.group);
    county.tex = node("path", { class: "tex" }, county.group);
    county.glyphs = node("g", { class: "glyphs" }, county.group);
    county.label = node("text", { class: "label", "text-anchor": "middle" }, county.group);
    county.label.textContent = county.name;
    county.h = 0; county.drawn = -1; county.lift = 0; county.liftTarget = 0;
    county.from = 0; county.target = 0; county.t0 = 0; county.dur = 0; county.value = null; county.colour = NO_DATA_COLOUR;
  });

  // --- camera
  const camera = { x: 0, y: 0, k: 0.6, vx: 0, vy: 0 };
  let frame = 0;
  let tween = null;
  const viewport = () => host.getBoundingClientRect();

  function clamp() {
    const { width, height } = viewport();
    const minX = width / 2 - 0.92 * WORLD.w * camera.k;
    const maxX = width / 2 - 0.08 * WORLD.w * camera.k;
    const minY = height / 2 - 0.92 * WORLD.h * camera.k;
    const maxY = height / 2 - 0.08 * WORLD.h * camera.k;
    camera.x = Math.min(maxX, Math.max(minX, camera.x));
    camera.y = Math.min(maxY, Math.max(minY, camera.y));
  }

  let lastK = 0;
  function applyCamera(time = 0) {
    const drift = state.ambient ? Math.sin(time / 9000) * 90 : 0;
    camGroup.setAttribute("transform", `translate(${(camera.x + drift).toFixed(1)} ${camera.y.toFixed(1)}) scale(${camera.k.toFixed(4)})`);
    const f = 1.22;
    const cloudDrift = (time / 1000) * 7;
    cloudGroup.setAttribute("transform", `translate(${((camera.x + drift) * f + cloudDrift).toFixed(1)} ${(camera.y * f).toFixed(1)}) scale(${(camera.k * f).toFixed(4)})`);
    cloudGroup.style.opacity = String(Math.max(0, Math.min(0.95, (1.45 - camera.k) * 1.4)));
    if (Math.abs(camera.k - lastK) > 0.002) {
      svg.style.setProperty("--inv", (1 / camera.k).toFixed(3));
      lastK = camera.k;
    }
  }

  const emitCamera = () => state.listeners.camera.forEach((fn) => fn(camera));

  function loop(now) {
    frame = 0;
    let busy = false;

    // county heights (load-in, data change, hover lift)
    for (const c of counties) {
      let h = c.h;
      if (c.dur >= 0 && now < c.t0 + c.dur) {
        const p = Math.max(0, (now - c.t0) / c.dur);
        h = c.from + (c.target - c.from) * easeOutExpo(p);
        busy = true;
      } else if (h !== c.target) {
        h = c.target;
      }
      c.h = h;
      const dl = c.liftTarget - c.lift;
      if (Math.abs(dl) > 0.05) { c.lift += dl * 0.28; busy = true; } else c.lift = c.liftTarget;
      const total = c.h + c.lift;
      if (Math.abs(total - c.drawn) > 0.04) {
        c.drawn = total;
        c.top.setAttribute("d", topPath(c.rings, total));
        c.tex.setAttribute("d", c.top.getAttribute("d"));
        const [a, b] = sidePaths(c.rings, total);
        c.sideA.setAttribute("d", a);
        c.sideB.setAttribute("d", b);
        const [gx, gy] = iso(c.centre[0], c.centre[1], total);
        c.glyphs.setAttribute("transform", `translate(${gx.toFixed(1)} ${gy.toFixed(1)})`);
        c.label.setAttribute("x", gx.toFixed(1));
        c.label.setAttribute("y", (gy + 34).toFixed(1));
      }
    }

    // camera tween / inertia
    if (tween) {
      const p = Math.min(1, (now - tween.t0) / tween.dur);
      const e = easeInOutCubic(p);
      camera.x = tween.from.x + (tween.to.x - tween.from.x) * e;
      camera.y = tween.from.y + (tween.to.y - tween.from.y) * e;
      camera.k = tween.from.k + (tween.to.k - tween.from.k) * e;
      if (p >= 1) tween = null;
      busy = true;
      emitCamera();
    } else if (Math.abs(camera.vx) > 0.02 || Math.abs(camera.vy) > 0.02) {
      camera.x += camera.vx * 16;
      camera.y += camera.vy * 16;
      camera.vx *= 0.93;
      camera.vy *= 0.93;
      clamp();
      busy = true;
      emitCamera();
    }
    applyCamera(now);
    if (busy || state.ambient) schedule();
  }

  function schedule() { if (!frame) frame = requestAnimationFrame(loop); }

  function cancelMotion() { tween = null; camera.vx = 0; camera.vy = 0; }

  function zoomAt(factor, cx, cy) {
    cancelMotion();
    const k = Math.max(0.32, Math.min(3.2, camera.k * factor));
    const real = k / camera.k;
    camera.x = cx - (cx - camera.x) * real;
    camera.y = cy - (cy - camera.y) * real;
    camera.k = k;
    clamp();
    emitCamera();
    schedule();
  }

  function flyTo(target, ms = 800) {
    cancelMotion();
    tween = { from: { ...camera }, to: target, t0: performance.now(), dur: ms };
    schedule();
  }

  function territoryBox() {
    const xs = []; const ys = [];
    counties.forEach((c) => c.rings.forEach((r) => r.pts.forEach(([x, y]) => {
      const [sx, sy] = iso(x, y, 80);
      xs.push(sx); ys.push(sy);
    })));
    return { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
  }

  function fitTarget(shiftX = 0, fill = 0.9) {
    const { width, height } = viewport();
    const box = territoryBox();
    const k = Math.min((width - shiftX) / (box.x1 - box.x0), height / (box.y1 - box.y0)) * fill;
    return {
      k,
      x: shiftX + (width - shiftX) / 2 - ((box.x0 + box.x1) / 2) * k,
      y: height / 2 - ((box.y0 + box.y1) / 2) * k,
    };
  }

  // --- pointer: drag, inertia, pinch, wheel
  const pointers = new Map();
  let moved = 0;
  let last = null;
  let pinch = 0;

  function hoverCounty(code, event) {
    if (state.hover === code) return;
    const previous = counties.find((c) => c.code === state.hover);
    if (previous) previous.liftTarget = previous.code === state.selected ? 14 : 0;
    state.hover = code;
    const county = counties.find((c) => c.code === code);
    if (county) county.liftTarget = 16;
    schedule();
    state.listeners.hover.forEach((fn) => fn(county || null, event));
  }

  if (interactive) {
    host.addEventListener("pointerdown", (event) => {
      if (event.target.closest("button, a, input, select")) return;
      cancelMotion();
      pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
      moved = 0;
      last = { x: event.clientX, y: event.clientY, t: performance.now() };
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        pinch = Math.hypot(a.x - b.x, a.y - b.y);
      }
    });

    host.addEventListener("pointermove", (event) => {
      const rect = viewport();
      if (!pointers.has(event.pointerId)) {
        const group = event.target.closest?.(".county");
        hoverCounty(group ? group.dataset.code : null, event);
        return;
      }
      const previous = pointers.get(event.pointerId);
      pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        const distance = Math.hypot(a.x - b.x, a.y - b.y);
        if (pinch) zoomAt(distance / pinch, (a.x + b.x) / 2 - rect.left, (a.y + b.y) / 2 - rect.top);
        pinch = distance;
        moved += 10;
        return;
      }
      const dx = event.clientX - previous.x;
      const dy = event.clientY - previous.y;
      moved += Math.abs(dx) + Math.abs(dy);
      if (moved > 5) {
        host.setPointerCapture?.(event.pointerId);
        host.classList.add("dragging");
        hoverCounty(null, event);
        camera.x += dx;
        camera.y += dy;
        clamp();
        const now = performance.now();
        const dt = Math.max(1, now - last.t);
        camera.vx = 0.8 * camera.vx + 0.2 * (dx / dt);
        camera.vy = 0.8 * camera.vy + 0.2 * (dy / dt);
        last = { x: event.clientX, y: event.clientY, t: now };
        emitCamera();
        schedule();
      }
    });

    const release = (event) => {
      const wasClick = moved <= 5 && pointers.size === 1;
      pointers.delete(event.pointerId);
      host.classList.remove("dragging");
      pinch = 0;
      if (wasClick && event.type === "pointerup") {
        const group = event.target.closest?.(".county");
        api.select(group ? group.dataset.code : null);
      }
      if (performance.now() - (last?.t || 0) > 90) { camera.vx = 0; camera.vy = 0; }
      schedule();
    };
    host.addEventListener("pointerup", release);
    host.addEventListener("pointercancel", release);
    host.addEventListener("pointerleave", () => hoverCounty(null));

    host.addEventListener("wheel", (event) => {
      event.preventDefault();
      const rect = viewport();
      const factor = Math.exp(-event.deltaY * (event.ctrlKey ? 0.012 : 0.0016));
      zoomAt(factor, event.clientX - rect.left, event.clientY - rect.top);
    }, { passive: false });

    host.addEventListener("keydown", (event) => {
      const step = 90;
      const rect = viewport();
      const keys = { ArrowLeft: [step, 0], ArrowRight: [-step, 0], ArrowUp: [0, step], ArrowDown: [0, -step] };
      if (keys[event.key] && event.target === host) {
        event.preventDefault();
        flyTo({ ...camera, x: camera.x + keys[event.key][0], y: camera.y + keys[event.key][1] }, 220);
      } else if (event.key === "+" || event.key === "=") zoomAt(1.25, rect.width / 2, rect.height / 2);
      else if (event.key === "-") zoomAt(0.8, rect.width / 2, rect.height / 2);
      else if (event.key === "0") flyTo(fitTarget(api.inset), 600);
      else if (event.key === "Escape") api.select(null);
      else if ((event.key === "Enter" || event.key === " ") && event.target.closest?.(".county")) {
        event.preventDefault();
        api.select(event.target.closest(".county").dataset.code);
      }
    });
  }

  // --- clouds (parallax layer above the map)
  if (background) {
    for (let i = 0; i < 12; i += 1) {
      const cx = rand() * WORLD.w * 1.1 - 200;
      const cy = rand() * WORLD.h * 0.9;
      const cloud = node("g", { class: "cloud", transform: `translate(${cx.toFixed(0)} ${cy.toFixed(0)})` }, cloudGroup);
      const size = 0.7 + rand() * 0.9;
      node("ellipse", { cx: 0, cy: 0, rx: 120 * size, ry: 26 * size }, cloud);
      node("ellipse", { cx: -50 * size, cy: -14 * size, rx: 60 * size, ry: 22 * size }, cloud);
      node("ellipse", { cx: 36 * size, cy: -18 * size, rx: 54 * size, ry: 24 * size }, cloud);
    }
  }

  // ----------------------------------------------------------------- public
  const api = {
    svg, host, counties, camera, inset: 0,
    on(event, fn) { state.listeners[event].push(fn); },

    /** values: {code: 0..1 | null}; glyphs: {code: "solar" | "wind" | "hydro"} */
    setValues(values, { tech = "all", glyphs = {}, animate = true } = {}) {
      state.tech = tech;
      const now = performance.now();
      counties.forEach((c) => {
        const value = values[c.code] ?? null;
        c.value = value;
        c.from = c.h;
        c.target = value === null ? NO_DATA_H : BASE_H + value * RANGE_H;
        const stagger = animate ? ((c.depth - depthMin) / depthSpan) * 520 : 0;
        c.t0 = now + stagger;
        c.dur = animate ? 950 : 0;
        c.colour = value === null ? NO_DATA_COLOUR : rampColour(tech, value);
        c.top.style.fill = value === null ? "url(#pt-nodata)" : c.colour;
        c.top.style.stroke = "";
        c.sideA.style.fill = shade(c.colour, 0.8);
        c.sideB.style.fill = shade(c.colour, 0.62);
        c.tex.setAttribute("fill", value === null ? "none" : `url(#pt-${tech})`);
        c.group.classList.toggle("no-data", value === null);

        // glyphs: one to three depending on the value
        const kind = glyphs[c.code];
        c.glyphs.replaceChildren();
        if (kind && value !== null) {
          const count = 1 + (value > 0.34) + (value > 0.68);
          const offsets = [[0, 0], [-26, 10], [26, 12]].slice(0, count);
          offsets.forEach(([dx, dy], index) => {
            const g = node("g", { class: `glyph glyph-${kind}`, transform: `translate(${dx} ${dy})` }, c.glyphs);
            g.innerHTML = GLYPHS[kind]();
            g.style.setProperty("--spin", `${2.6 + index * 0.7}s`);
          });
        }
      });
      if (!animate) counties.forEach((c) => { c.dur = 0; });
      schedule();
      state.listeners.update.forEach((fn) => fn(counties));
    },

    select(code) {
      const same = state.selected === code;
      if (same && code !== null) return;
      const previous = counties.find((c) => c.code === state.selected);
      if (previous) { previous.liftTarget = previous.code === state.hover ? 16 : 0; previous.group.classList.remove("selected"); }
      state.selected = code;
      const county = counties.find((c) => c.code === code);
      if (county) { county.liftTarget = 18; county.group.classList.add("selected"); layer.appendChild(county.group); }
      else if (layer.children.length) counties.forEach((c) => layer.appendChild(c.group));
      schedule();
      state.listeners.select.forEach((fn) => fn(county || null));
    },

    flyToCounty(code, zoom = 1.35) {
      const county = counties.find((c) => c.code === code);
      if (!county) return;
      const { width, height } = viewport();
      const [sx, sy] = iso(county.centre[0], county.centre[1], 60);
      const cx = width / 2 + api.inset / 2;
      flyTo({ k: zoom, x: cx - sx * zoom, y: height / 2 - sy * zoom }, 850);
    },

    setCamera(sx, sy, ms = 0) { // world point -> viewport centre
      const { width, height } = viewport();
      const target = { k: camera.k, x: width / 2 - sx * camera.k, y: height / 2 - sy * camera.k };
      if (ms) flyTo(target, ms); else { cancelMotion(); camera.x = target.x; camera.y = target.y; clamp(); applyCamera(); emitCamera(); }
    },

    zoomBy(factor) { const r = viewport(); zoomAt(factor, r.width / 2, r.height / 2); },
    fit(animate = true, shiftX = api.inset, fill = 0.9) {
      const target = fitTarget(shiftX, fill);
      if (animate) flyTo(target, 700); else { Object.assign(camera, target); clamp(); applyCamera(); emitCamera(); }
    },
    ambient(on) { state.ambient = on; schedule(); },
    get selected() { return state.selected; },
    destroy() { cancelAnimationFrame(frame); host.replaceChildren(); host.classList.remove("scene-host"); },
  };

  new ResizeObserver(() => { clamp(); applyCamera(); emitCamera(); }).observe(host);
  api.fit(false);
  applyCamera();
  schedule();
  return api;
}

export { WORLD };
