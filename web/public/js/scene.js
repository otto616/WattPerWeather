// The Catalonia diorama: 43 extruded counties on a sea-and-land table, drawn in SVG,
// with a draggable / zoomable camera. Used by the atlas (interactive) and the login (ambient).
import { FRANCE, ISLANDS, PORTUGAL, SPAIN, ringOf } from "./geo.js";
import { CITIES, RIVERS, WIND } from "./places.js";
import { loadRelief } from "./relief.js";

let sceneCount = 0;
import {
  NO_DATA_COLOUR, PROJ, SLAB, plane, WORLD, easeInOutCubic, easeOutExpo, iso, prepare, rampColour, shade, sidePaths, topPath,
} from "./iso.js";

const NS = "http://www.w3.org/2000/svg";

function node(name, attrs = {}, parent) {
  const element = document.createElementNS(NS, name);
  Object.entries(attrs).forEach(([key, value]) => element.setAttribute(key, value));
  parent?.appendChild(element);
  return element;
}

const BASE_H = 16;        // every county is at least this tall
const RANGE_H = 205;      // extra height for a value of 1
const NO_DATA_H = 8;
const LAND_H = 12;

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
  const uid = (sceneCount += 1);
  let destroyed = false;
  const svg = node("svg", { class: "scene", width: "100%", height: "100%", role: "img",
    "aria-label": "Isometric map of the 43 counties of Catalonia" }, host);
  const defs = node("defs", {}, svg);
  patterns(defs);

  const camGroup = node("g", { class: "cam" }, svg);
  const cloudGroup = node("g", { class: "clouds" }, svg);

  // --- table: sea, waves, the Iberian peninsula and France around Catalonia
  const world = node("g", { class: "world" }, camGroup);
  const p = (x, y, z = 0) => iso(x, y, z).map((v) => v.toFixed(1)).join(" ");
  node("path", { class: "slab-side", d: `M${p(SLAB.x0, SLAB.y1)}L${p(SLAB.x1, SLAB.y1)}L${p(SLAB.x1, SLAB.y1, -SLAB.depth)}L${p(SLAB.x0, SLAB.y1, -SLAB.depth)}Z` }, world);
  node("path", { class: "sea", d: `M${p(SLAB.x0, SLAB.y0)}L${p(SLAB.x1, SLAB.y0)}L${p(SLAB.x1, SLAB.y1)}L${p(SLAB.x0, SLAB.y1)}Z` }, world);

  const waves = node("g", { class: "waves" }, world);
  let seed = 7;
  const rand = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let i = 0; i < 200; i += 1) {
    const x = SLAB.x0 + rand() * (SLAB.x1 - SLAB.x0);
    const y = SLAB.y0 + rand() * (SLAB.y1 - SLAB.y0);
    const len = 70 + rand() * 90;
    const [x1, y1] = iso(x, y);
    const [x2, y2] = iso(x + len, y);
    const wave = node("path", { class: "wave", d: `M${x1.toFixed(1)} ${y1.toFixed(1)}Q${((x1 + x2) / 2).toFixed(1)} ${(y1 - 6).toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}` }, waves);
    wave.style.animationDelay = `${(-rand() * 6).toFixed(2)}s`;
  }

  const LANDS = [
    ["france", FRANCE, LAND_H, "França"], ["portugal", PORTUGAL, LAND_H, "Portugal"], ["spain", SPAIN, LAND_H + 4, "Espanya"],
    ...Object.entries(ISLANDS).map(([name, pts]) => ["island", pts, LAND_H, name]),
  ];
  const landPaths = [];
  const landShapes = [];
  LANDS.forEach(([kind, pts, height]) => {
    const ring = ringOf(pts);
    landPaths.push(topPath(ring, 0));
    const [left, right] = sidePaths(ring, height);
    const land = node("g", { class: `land ${kind}` }, world);
    node("path", { class: "land-side a", d: left }, land);
    node("path", { class: "land-side b", d: right }, land);
    node("path", { class: "land-top", d: topPath(ring, height) }, land);
    node("path", { class: "land-tex", d: topPath(ring, height) }, land);
    landShapes.push({ land, d: topPath(ring, height), height });
  });
  // quiet geography labels (big, low contrast) so the neighbours read at a glance when zoomed out
  [["Espanya", -2.9, 40.4, 150], ["Portugal", -8.2, 39.4, 90], ["França", 1.2, 44.1, 110], ["Mar Mediterrani", 2.6, 38.3, 90], ["Oceà Atlàntic", -10.1, 42.0, 70]].forEach(([text, lon, lat, size]) => {
    const [x, y] = iso(...[(lon - 0.1) * Math.cos((41.7 * Math.PI) / 180) * 700, (42.9 - lat) * 700]);
    const label = node("text", { class: "geo-label", x: x.toFixed(0), y: y.toFixed(0), "font-size": size, "text-anchor": "middle" }, world);
    label.textContent = text;
  });

  // --- counties
  const shoreLayer = node("g", { class: "shore" }, world);
  const shadowLayer = node("g", { class: "shadows" }, world);
  const layer = node("g", { class: "counties" }, world);
  const counties = geojson.features.map(prepare).sort((a, b) => a.depth - b.depth);
  const depthMin = counties[0].depth;
  const depthSpan = counties[counties.length - 1].depth - depthMin;
  const state = { tech: "all", selected: null, hover: null, sun: { dx: 0, dy: 0.28 }, tod: "noon", ambient, listeners: { select: [], hover: [], camera: [], update: [] } };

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
    county.clip = node("path", {}, node("clipPath", { id: `cp-${county.code}-${uid}` }, defs));
    county.h = 0; county.drawn = -1; county.lift = 0; county.liftTarget = 0;
    county.from = 0; county.target = 0; county.t0 = 0; county.dur = 0; county.value = null; county.colour = NO_DATA_COLOUR;
  });

  // ----- shore halo and drop shadows (static footprints, the shadow is offset by the tile height)
  const flatPath = (c) => topPath(c.rings, 0);
  counties.forEach((c) => {
    c.shore = node("path", { class: "shore-halo", d: flatPath(c) }, shoreLayer);
    c.shadow = node("path", { class: "shadow", d: flatPath(c) }, shadowLayer);
  });

  const inside = (c, x, y) => {
    let hit = false;
    for (const ring of c.rings) {
      const pts = ring.pts;
      for (let i = 0, j = pts.length - 1; i < pts.length; j = i, i += 1) {
        const [xi, yi] = pts[i];
        const [xj, yj] = pts[j];
        if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) hit = !hit;
      }
    }
    return hit;
  };
  const countyAt = (x, y) => counties.find((c) => inside(c, x, y)) || null;

  // ----- rivers and wind streamlines: polylines split by county so every piece rides on its own tile
  const lines = [];       // {county, path, pts:[[x,y]], lift}
  function addLine(kind, pts, extra = {}) {
    let run = null;
    const flush = () => {
      if (run && run.pts.length > 1) {
        const path = node("path", { class: kind }, run.county.group);
        Object.entries(extra.style || {}).forEach(([k, v]) => path.style.setProperty(k, v));
        lines.push({ county: run.county, path, pts: run.pts, lift: extra.lift ?? 2 });
        run.county.group.insertBefore(path, run.county.glyphs);
      }
      run = null;
    };
    pts.forEach(([x, y]) => {
      const c = countyAt(x, y);
      if (!c) { flush(); return; }
      if (!run || run.county !== c) { const last = run?.pts.at(-1); flush(); run = { county: c, pts: last ? [last] : [] }; }
      run.pts.push([x, y]);
    });
    flush();
  }
  const densify = (pts, step) => {
    const out = [pts[0]];
    for (let i = 1; i < pts.length; i += 1) {
      const [x0, y0] = pts[i - 1];
      const [x1, y1] = pts[i];
      const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / step));
      for (let k = 1; k <= n; k += 1) out.push([x0 + ((x1 - x0) * k) / n, y0 + ((y1 - y0) * k) / n]);
    }
    return out;
  };
  RIVERS.forEach((river) => addLine("river", densify(river.pts.map(plane), 16), { style: { "--w": 2 + river.flow * 1.4 } }));

  const windSeed = { v: 11 };
  const wr = () => { windSeed.v = (windSeed.v * 16807) % 2147483647; return windSeed.v / 2147483647; };
  for (let i = 0; i < 90; i += 1) {
    const x = 60 + wr() * 1400;
    const y = 20 + wr() * 1500;
    if (!countyAt(x, y)) continue;
    const phase = wr() * 6;
    const pts = [];
    for (let s = 0; s < 14; s += 1) {
      const bend = Math.sin(s * 0.55 + phase) * 0.35;
      pts.push([x + WIND.dx * s * 26 + bend * 18, y + WIND.dy * s * 26 - bend * 8]);
    }
    addLine("wind-line", pts, { lift: 30, style: { "--d": `${(wr() * -5).toFixed(2)}s`, "--len": `${(40 + wr() * 70).toFixed(0)}` } });
  }

  // ----- mini skylines on the main cities
  const citySeed = { v: 5 };
  const cr = () => { citySeed.v = (citySeed.v * 16807) % 2147483647; return citySeed.v / 2147483647; };
  const cities = CITIES.map((city) => {
    const [x, y] = plane(city.at);
    const county = countyAt(x, y);
    if (!county) return null;
    const group = node("g", { class: "city" }, county.group);
    county.group.insertBefore(group, county.glyphs);
    const count = Math.round(3 + city.size * 4);
    for (let i = 0; i < count; i += 1) {
      const bx = (cr() - 0.5) * 22 * Math.sqrt(city.size);
      const by = (cr() - 0.5) * 9 * Math.sqrt(city.size);
      const w = 5 + cr() * 5;
      const height = 7 + cr() * 20 * city.size ** 0.7;
      const b = node("g", { class: "bld", transform: `translate(${bx.toFixed(1)} ${by.toFixed(1)})` }, group);
      node("rect", { class: "bld-front", x: -w / 2, y: -height, width: w, height }, b);
      node("path", { class: "bld-top", d: `M${-w / 2} ${-height}l${w * 0.35} ${-w * 0.3}h${w}l${-w * 0.35} ${w * 0.3}Z` }, b);
      for (let wy = 3; wy < height - 2; wy += 4) node("rect", { class: "win", x: -w / 2 + 1.5, y: -height + wy, width: w - 3, height: 1.4 }, b);
    }
    const label = node("text", { class: "city-label", y: 12, "text-anchor": "middle" }, group);
    label.textContent = city.name;
    return { county, group, xy: [x, y] };
  }).filter(Boolean);
  const cityXY = (city) => city.xy;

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

  let pendingFit = null;
  let lastK = 0;
  function applyCamera(time = 0) {
    const drift = state.ambient ? Math.sin(time / 9000) * 90 : 0;
    camGroup.setAttribute("transform", `translate(${(camera.x + drift).toFixed(1)} ${camera.y.toFixed(1)}) scale(${camera.k.toFixed(4)})`);
    const f = 1.22;
    const cloudDrift = (time / 1000) * 7;
    cloudGroup.setAttribute("transform", `translate(${((camera.x + drift) * f + cloudDrift).toFixed(1)} ${(camera.y * f).toFixed(1)}) scale(${(camera.k * f).toFixed(4)})`);
    cloudGroup.style.opacity = String(Math.max(0, Math.min(0.95, (1.45 - camera.k) * 1.4)));
    host.classList.toggle("far", camera.k < 0.3);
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
        c.clip.setAttribute("d", c.top.getAttribute("d"));
        c.relief?.setAttribute("transform", `translate(${PROJ.ox} ${(PROJ.oy - total).toFixed(1)}) scale(1 ${PROJ.tilt})`);
        const [a, b] = sidePaths(c.rings, total);
        c.sideA.setAttribute("d", a);
        c.sideB.setAttribute("d", b);
        const [gx, gy] = iso(c.centre[0], c.centre[1], total);
        c.glyphs.setAttribute("transform", `translate(${gx.toFixed(1)} ${gy.toFixed(1)})`);
        c.label.setAttribute("x", gx.toFixed(1));
        c.label.setAttribute("y", (gy + 34).toFixed(1));
        c.shadow.setAttribute("transform", `translate(${(state.sun.dx * total).toFixed(1)} ${(state.sun.dy * total).toFixed(1)})`);
        c.moved = true;
      }
    }

    // rivers, wind and skylines follow the height of the tile they stand on
    for (const l of lines) {
      if (!l.county.moved && l.built) continue;
      const z = l.county.drawn + l.lift;
      l.path.setAttribute("d", l.pts.map(([x, y], i) => `${i ? "L" : "M"}${iso(x, y, z).map((v) => v.toFixed(1)).join(" ")}`).join(""));
      l.built = true;
    }
    for (const city of cities) {
      if (!city.county.moved && city.built) continue;
      const c = city.county;
      city.group.setAttribute("transform", `translate(${iso(...cityXY(city), c.drawn).map((v) => v.toFixed(1)).join(" ")})`);
      city.built = true;
    }
    counties.forEach((c) => { c.moved = false; });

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
    const k = Math.max(0.11, Math.min(3.2, camera.k * factor));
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
    const room = width - shiftX - api.insetRight;        // the part of the map that no panel covers
    const k = Math.min(room / (box.x1 - box.x0), height / (box.y1 - box.y0)) * fill;
    return {
      k,
      x: shiftX + room / 2 - ((box.x0 + box.x1) / 2) * k,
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
    for (let i = 0; i < 28; i += 1) {
      const cx = rand() * WORLD.w * 1.1 - 200;
      const cy = rand() * WORLD.h * 0.9;
      const cloud = node("g", { class: "cloud", transform: `translate(${cx.toFixed(0)} ${cy.toFixed(0)})` }, cloudGroup);
      const size = 0.7 + rand() * 0.9;
      node("ellipse", { cx: 0, cy: 0, rx: 120 * size, ry: 26 * size }, cloud);
      node("ellipse", { cx: -50 * size, cy: -14 * size, rx: 60 * size, ry: 22 * size }, cloud);
      node("ellipse", { cx: 36 * size, cy: -18 * size, rx: 54 * size, ry: 24 * size }, cloud);
    }
  }

  // ----- relief shading (optional: only if data/relief.json exists)
  loadRelief().then((relief) => {
    if (!relief || destroyed) return;
    const picture = (id, r) => node("image", { id: `${id}-${uid}`, href: r.url, x: r.x.toFixed(1), y: r.y.toFixed(1),
      width: r.width.toFixed(1), height: r.height.toFixed(1), preserveAspectRatio: "none" }, defs);
    picture("rel-ib", relief.iberia);
    picture("rel-cat", relief.catalonia);
    landShapes.forEach(({ land, d, height }, i) => {
      node("path", { d }, node("clipPath", { id: `cl-${uid}-${i}` }, defs));
      const g = node("g", { class: "relief", "clip-path": `url(#cl-${uid}-${i})` }, land);
      node("use", { href: `#rel-ib-${uid}`, transform: `translate(${PROJ.ox} ${(PROJ.oy - height).toFixed(1)}) scale(1 ${PROJ.tilt})` }, g);
    });
    counties.forEach((c) => {
      const g = node("g", { class: "relief", "clip-path": `url(#cp-${c.code}-${uid})` }, c.group);
      c.group.insertBefore(g, c.tex);
      c.relief = node("use", { href: `#rel-cat-${uid}` }, g);
      c.drawn = -1; // redraw once to place it
    });
    schedule();
  });

  // ----------------------------------------------------------------- public
  const api = {
    svg, host, counties, camera, inset: 0, insetRight: 0, landPaths,
    on(event, fn) { state.listeners[event].push(fn); },

    /** values: {code: 0..1 | null}; glyphs: {code: "solar" | "wind" | "hydro"} */
    setValues(values, { tech = "all", glyphs = {}, animate = true } = {}) {
      state.tech = tech;
      svg.dataset.tech = tech;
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
      const cx = (api.inset + width - api.insetRight) / 2;
      flyTo({ k: zoom, x: cx - sx * zoom, y: height / 2 - sy * zoom }, 850);
    },

    setCamera(sx, sy, ms = 0) { // world point -> viewport centre
      const { width, height } = viewport();
      const target = { k: camera.k, x: width / 2 - sx * camera.k, y: height / 2 - sy * camera.k };
      if (ms) flyTo(target, ms); else { cancelMotion(); camera.x = target.x; camera.y = target.y; clamp(); applyCamera(); emitCamera(); }
    },

    zoomBy(factor) { const r = viewport(); zoomAt(factor, r.width / 2, r.height / 2); },
    fit(animate = true, shiftX = api.inset, fill = 0.9) {
      const { width, height } = viewport();
      if (!width || !height) { pendingFit = [shiftX, fill]; return; }   // still being laid out: fit as soon as it has a size
      const target = fitTarget(shiftX, fill);
      if (animate) flyTo(target, 700); else { Object.assign(camera, target); clamp(); applyCamera(); emitCamera(); }
    },
    ambient(on) { state.ambient = on; schedule(); },

    /** morning | noon | evening | night: sun direction (shadows), tint and lights */
    setTimeOfDay(name) {
      const suns = { morning: { dx: -0.55, dy: 0.2 }, noon: { dx: 0, dy: 0.26 }, evening: { dx: 0.6, dy: 0.2 }, night: { dx: 0, dy: 0 } };
      state.tod = name;
      state.sun = suns[name] || suns.noon;
      ["morning", "noon", "evening", "night"].forEach((t) => svg.classList.toggle(`tod-${t}`, t === name));
      host.dataset.tod = name;
      counties.forEach((c) => { c.drawn = -1; });
      schedule();
    },
    get timeOfDay() { return state.tod; },
    get selected() { return state.selected; },
    destroy() { destroyed = true; resizeObserver.disconnect(); cancelAnimationFrame(frame); host.replaceChildren(); host.classList.remove("scene-host"); },
  };

  const resizeObserver = new ResizeObserver(() => {
    if (destroyed) return;
    const { width, height } = viewport();
    if (pendingFit && width && height) { const [shiftX, fill] = pendingFit; pendingFit = null; api.fit(false, shiftX, fill); return; }
    clamp(); applyCamera(); emitCamera();
  });
  resizeObserver.observe(host);
  api.fit(false);
  applyCamera();
  schedule();
  return api;
}

export { WORLD };
