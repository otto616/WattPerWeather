// Isometric geometry for the Catalonia diorama: projection, extrusion paths, colour ramps.
// Everything here is pure (no DOM), so the scene code only wires it to SVG.

// Plane: lon/lat -> pixels (equirectangular, corrected for the latitude of Catalonia).
const K = 700;                       // px per degree of latitude
const LON0 = 0.1;
const LAT1 = 42.9;
const COS = Math.cos((41.7 * Math.PI) / 180);

export const plane = ([lon, lat]) => [(lon - LON0) * COS * K, (LAT1 - lat) * K];

// The table the Iberian peninsula stands on, in plane coordinates (west to Portugal, east to the Balearics).
const corner = (lon, lat) => plane([lon, lat]);
const [SX0, SY0] = corner(-10.9, 44.7);
const [SX1, SY1] = corner(4.9, 35.3);
export const SLAB = { x0: SX0, y0: SY0, x1: SX1, y1: SY1, depth: 90 };

// North stays up and south goes straight down the screen; the map is only tilted (like a table seen
// from the south), and z goes up. Walls facing south are the only ones visible.
const TILT = 0.6;
const OX = -SLAB.x0 + 90;
const OY = -SLAB.y0 * TILT + 520;

export const iso = (x, y, z = 0) => [x + OX, y * TILT - z + OY];
export const PROJ = { ox: OX, oy: OY, tilt: TILT };  // for flat pictures laid on the ground: translate(ox, oy - z) scale(1, tilt)

export const WORLD = {
  w: Math.ceil(SLAB.x1 - SLAB.x0 + 180),
  h: Math.ceil((SLAB.y1 - SLAB.y0) * TILT + 520 + SLAB.depth + 90),
};

// ----------------------------------------------------------------- geometry
export function signedArea(pts) {
  let sum = 0;
  for (let i = 0; i < pts.length; i += 1) {
    const [x1, y1] = pts[i];
    const [x2, y2] = pts[(i + 1) % pts.length];
    sum += x1 * y2 - x2 * y1;
  }
  return sum / 2;
}

export function centroid(pts) {
  const area = signedArea(pts);
  if (!area) return pts[0];
  let cx = 0;
  let cy = 0;
  for (let i = 0; i < pts.length; i += 1) {
    const [x1, y1] = pts[i];
    const [x2, y2] = pts[(i + 1) % pts.length];
    const cross = x1 * y2 - x2 * y1;
    cx += (x1 + x2) * cross;
    cy += (y1 + y2) * cross;
  }
  return [cx / (6 * area), cy / (6 * area)];
}

/** Turn a GeoJSON feature into rings in plane coordinates plus a label point. */
export function prepare(feature) {
  const geometry = feature.geometry;
  const polygons = geometry.type === "MultiPolygon" ? geometry.coordinates : [geometry.coordinates];
  const rings = [];
  let best = null;
  polygons.forEach((polygon) => polygon.forEach((ring, index) => {
    const pts = ring.map(plane);
    pts.pop(); // GeoJSON rings repeat the first point
    const area = signedArea(pts);
    const entry = { pts, hole: index > 0, sign: Math.sign(area) || 1, area: Math.abs(area) };
    rings.push(entry);
    if (!entry.hole && (!best || entry.area > best.area)) best = entry;
  }));
  const [cx, cy] = centroid(best.pts);
  return { code: feature.properties.code, name: feature.properties.name, rings, centre: [cx, cy], depth: cy };
}

const fix = (n) => n.toFixed(1);

/** Top face of an extruded shape at height h. */
export function topPath(rings, h) {
  let d = "";
  for (const ring of rings) {
    ring.pts.forEach(([x, y], i) => {
      const [sx, sy] = iso(x, y, h);
      d += `${i ? "L" : "M"}${fix(sx)} ${fix(sy)}`;
    });
    d += "Z";
  }
  return d;
}

/**
 * Visible side faces, split in two paths by how much they face east or west (two shades).
 * Only edges whose outward normal points south, to the viewer, are drawn.
 */
export function sidePaths(rings, h, z0 = 0) {
  let left = "";
  let right = "";
  for (const ring of rings) {
    const dir = ring.sign * (ring.hole ? -1 : 1);
    const n = ring.pts.length;
    for (let i = 0; i < n; i += 1) {
      const p = ring.pts[i];
      const q = ring.pts[(i + 1) % n];
      const nx = (q[1] - p[1]) * dir;
      const ny = -(q[0] - p[0]) * dir;
      if (ny <= 0) continue;
      const [ax, ay] = iso(p[0], p[1], z0);
      const [bx, by] = iso(q[0], q[1], z0);
      const [cx, cy] = iso(q[0], q[1], h);
      const [ex, ey] = iso(p[0], p[1], h);
      const face = `M${fix(ax)} ${fix(ay)}L${fix(bx)} ${fix(by)}L${fix(cx)} ${fix(cy)}L${fix(ex)} ${fix(ey)}Z`;
      if (nx >= 0) right += face; else left += face;
    }
  }
  return [left, right];
}

// ------------------------------------------------------------------ colours
const hex = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
const toHex = (rgb) => `#${rgb.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, "0")).join("")}`;

export const RAMPS = {
  solar: ["#FFF3C9", "#FBCB52", "#EF9314", "#97480A"],
  wind: ["#D8F2EA", "#6FD0B8", "#12A38A", "#0A5E52"],
  hydro: ["#DCEBFA", "#8DBCEE", "#2D7DD2", "#173F73"],
  all: ["#F3F1C6", "#BADFA0", "#4CB08A", "#12565E"],
};
export const NO_DATA_COLOUR = "#D3DBD8";

export function rampColour(tech, value) {
  const stops = RAMPS[tech] || RAMPS.all;
  const t = Math.max(0, Math.min(1, value)) * (stops.length - 1);
  const i = Math.min(stops.length - 2, Math.floor(t));
  const f = t - i;
  const a = hex(stops[i]);
  const b = hex(stops[i + 1]);
  return toHex(a.map((v, k) => v + (b[k] - v) * f));
}

export const shade = (colour, factor) => toHex(hex(colour).map((v) => v * factor));

export const easeOutExpo = (t) => (t >= 1 ? 1 : 1 - 2 ** (-10 * t));
export const easeInOutCubic = (t) => (t < 0.5 ? 4 * t * t * t : 1 - ((-2 * t + 2) ** 3) / 2);
