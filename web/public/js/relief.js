// Relief shading from the elevation grids in data/relief.json (built once by scripts/build_relief.py).
// It turns each grid into a transparent hillshade picture (light from the north-west): black where the
// ground faces away from the light, white where it faces it. The scene lays it over the land and the counties.
import { plane } from "./iso.js";

const M_PER_PLANE_PX = 111000 / 700; // one pixel of the plane in metres (700 px per degree of latitude)
const EXAGGERATION = 3.2;              // a flat 90 m model needs help to read as mountains
const ALT = (42 * Math.PI) / 180;    // sun altitude
const LIGHT = [-Math.cos(ALT) * Math.SQRT1_2, -Math.cos(ALT) * Math.SQRT1_2, Math.sin(ALT)]; // from the north-west (x east, y south)

// Separable box blur, applied twice: it hides the faceting that comes from interpolating a coarse grid.
function blur(data, width, height, radius) {
  const tmp = new Float32Array(data.length);
  for (let pass = 0; pass < 2; pass += 1) {
    for (let y = 0; y < height; y += 1) {
      let sum = 0;
      const row = y * width;
      for (let x = -radius; x <= radius; x += 1) sum += data[row + Math.min(width - 1, Math.max(0, x))];
      for (let x = 0; x < width; x += 1) {
        tmp[row + x] = sum / (2 * radius + 1);
        sum += data[row + Math.min(width - 1, x + radius + 1)] - data[row + Math.max(0, x - radius)];
      }
    }
    for (let x = 0; x < width; x += 1) {
      let sum = 0;
      for (let y = -radius; y <= radius; y += 1) sum += tmp[Math.min(height - 1, Math.max(0, y)) * width + x];
      for (let y = 0; y < height; y += 1) {
        data[y * width + x] = sum / (2 * radius + 1);
        sum += tmp[Math.min(height - 1, y + radius + 1) * width + x] - tmp[Math.max(0, y - radius) * width + x];
      }
    }
  }
}

function shade(grid, scale, exaggeration = EXAGGERATION) {
  const { lon0, lat0, step, cols, rows, h } = grid;
  const [xA, yA] = plane([lon0, lat0]);
  const [xB, yB] = plane([lon0 + (cols - 1) * step, lat0 - (rows - 1) * step]);
  const width = Math.max(2, Math.round((xB - xA) * scale));
  const height = Math.max(2, Math.round((yB - yA) * scale));
  const cell = M_PER_PLANE_PX / scale;

  const elevation = new Float32Array(width * height);
  for (let y = 0; y < height; y += 1) {
    const v = (y / (height - 1)) * (rows - 1);
    const j = Math.min(rows - 2, Math.floor(v));
    const fy = v - j;
    for (let x = 0; x < width; x += 1) {
      const u = (x / (width - 1)) * (cols - 1);
      const i = Math.min(cols - 2, Math.floor(u));
      const fx = u - i;
      const a = h[j * cols + i]; const b = h[j * cols + i + 1];
      const c = h[(j + 1) * cols + i]; const d = h[(j + 1) * cols + i + 1];
      elevation[y * width + x] = (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy;
    }
  }

  blur(elevation, width, height, Math.round(((step * 700) * scale) * 0.7)); // ~0.7 grid cells

  const canvas = document.createElement("canvas");
  canvas.width = width; canvas.height = height;
  const ctx = canvas.getContext("2d");
  const image = ctx.createImageData(width, height);
  const flat = Math.sin(ALT);
  for (let y = 1; y < height - 1; y += 1) {
    for (let x = 1; x < width - 1; x += 1) {
      const k = y * width + x;
      const e = elevation[k];
      if (e <= 1) continue; // sea level: nothing to draw
      const dzdx = ((elevation[k + 1] - elevation[k - 1]) / (2 * cell)) * exaggeration;
      const dzdy = ((elevation[k + width] - elevation[k - width]) / (2 * cell)) * exaggeration;
      const norm = Math.hypot(dzdx, dzdy, 1);
      const rel = Math.max(0, (-dzdx * LIGHT[0] - dzdy * LIGHT[1] + LIGHT[2]) / norm) / flat;
      let shadow = rel < 1 ? Math.min(0.4, (1 - rel) * 0.7) : 0;
      const light = rel > 1 ? Math.min(0.3, (rel - 1) * 0.6) : 0;
      shadow += Math.min(0.05, e / 50000); // high ground a little darker
      const p = k * 4;
      if (light > shadow) { image.data[p] = 255; image.data[p + 1] = 255; image.data[p + 2] = 255; image.data[p + 3] = Math.round((light - shadow) * 255); }
      else { image.data[p] = 18; image.data[p + 1] = 32; image.data[p + 2] = 28; image.data[p + 3] = Math.round((shadow - light) * 255); }
    }
  }
  ctx.putImageData(image, 0, 0);
  // a data: URL (not a blob:) so the strict Content-Security-Policy of the web does not need loosening
  return { url: canvas.toDataURL("image/png"), x: xA, y: yA, width: xB - xA, height: yB - yA };
}

let promise;

/** Resolves to {iberia, catalonia} (each {url, x, y, width, height} in plane units) or null if there is no data. */
export function loadRelief() {
  promise ??= fetch("/data/relief.json")
    .then((r) => (r.ok ? r.json() : null))
    .then((data) => (data ? { iberia: shade(data.iberia, 0.12, 9), catalonia: shade(data.catalonia, 0.5) } : null))
    .catch(() => null);
  return promise;
}
