// Real terrain of Catalonia and its surroundings (data/terrain.bin, built by scripts/build_terrain.py):
// loads the elevation grid, converts lon/lat to kilometres on the table, and paints the base map picture
// (hypsometric tints, hill shading, sea-floor depth) that the 3D scene lays on the relief.

export const V_EXAG = 2.4;       // vertical exaggeration of the relief
const SEA_FLOOR = 0.16;          // the sea floor is flattened so the model stays a shallow slab

let loading;

/** Resolves to the terrain description, or rejects when the file is missing. */
export function loadTerrain() {
  loading ??= (async () => {
    const [meta, buffer] = await Promise.all([
      fetch("/data/terrain.json").then((r) => { if (!r.ok) throw new Error("no terrain"); return r.json(); }),
      fetch("/data/terrain.bin").then((r) => { if (!r.ok) throw new Error("no terrain"); return r.arrayBuffer(); }),
    ]);
    const raw = new Uint16Array(buffer);
    const { width: W, height: H } = meta;
    const heights = new Float32Array(W * H);
    for (let i = 0; i < heights.length; i += 1) heights[i] = raw[i] / meta.scale - meta.offset;
    const kmLon = 111.32 * meta.cos_lat;
    const kmLat = 110.57;
    const lonC = (meta.lon0 + meta.lon1) / 2;
    const latC = (meta.lat0 + meta.lat1) / 2;
    const terrain = {
      meta, W, H, heights, lonC, latC, kmLon, kmLat,
      widthKm: (meta.lon1 - meta.lon0) * kmLon, heightKm: (meta.lat1 - meta.lat0) * kmLat,
      cellKm: ((meta.lon1 - meta.lon0) * kmLon) / W,
    };
    terrain.toWorld = (lon, lat) => [(lon - lonC) * kmLon, -(lat - latC) * kmLat];
    terrain.toLonLat = (x, z) => [lonC + x / kmLon, latC - z / kmLat];
    terrain.elevation = (lon, lat) => sample(terrain, heights, (lon - meta.lon0) / (meta.lon1 - meta.lon0), (meta.lat1 - lat) / (meta.lat1 - meta.lat0));
    terrain.yOf = (e) => (e >= 0 ? (e / 1000) * V_EXAG : (e / 1000) * V_EXAG * SEA_FLOOR);
    terrain.groundY = (x, z) => {
      const [lon, lat] = terrain.toLonLat(x, z);
      return terrain.yOf(terrain.elevation(lon, lat));
    };
    shadeGrids(terrain);
    return terrain;
  })();
  return loading;
}

/** Bilinear sample of a W x H grid at normalised (u, v), v from the top (north). */
function sample(t, grid, u, v) {
  const fx = Math.min(t.W - 1.001, Math.max(0, u * (t.W - 1)));
  const fy = Math.min(t.H - 1.001, Math.max(0, v * (t.H - 1)));
  const x = Math.floor(fx); const y = Math.floor(fy);
  const dx = fx - x; const dy = fy - y;
  const i = y * t.W + x;
  return (grid[i] * (1 - dx) + grid[i + 1] * dx) * (1 - dy) + (grid[i + t.W] * (1 - dx) + grid[i + t.W + 1] * dx) * dy;
}

// ------------------------------------------------------------------ shading (once per terrain)
function shadeGrids(t) {
  const { W, H, heights } = t;
  const hill = new Float32Array(W * H);
  const cavity = new Float32Array(W * H);
  const slopeGrid = new Float32Array(W * H);
  const zenith = (50 * Math.PI) / 180;
  const azimuth = (315 * Math.PI) / 180;
  const cell = t.cellKm * 1000;
  const zf = 2.2;
  const blur = new Float32Array(W * H);
  // cheap box blur (radius 6 cells) to find valleys and ridges
  const tmp = new Float32Array(W * H);
  const R = 6;
  for (let y = 0; y < H; y += 1) {
    let sum = 0;
    for (let x = -R; x <= R; x += 1) sum += heights[y * W + Math.min(W - 1, Math.max(0, x))];
    for (let x = 0; x < W; x += 1) {
      tmp[y * W + x] = sum / (2 * R + 1);
      sum += heights[y * W + Math.min(W - 1, x + R + 1)] - heights[y * W + Math.max(0, x - R)];
    }
  }
  for (let x = 0; x < W; x += 1) {
    let sum = 0;
    for (let y = -R; y <= R; y += 1) sum += tmp[Math.min(H - 1, Math.max(0, y)) * W + x];
    for (let y = 0; y < H; y += 1) {
      blur[y * W + x] = sum / (2 * R + 1);
      sum += tmp[Math.min(H - 1, y + R + 1) * W + x] - tmp[Math.max(0, y - R) * W + x];
    }
  }
  for (let y = 1; y < H - 1; y += 1) {
    for (let x = 1; x < W - 1; x += 1) {
      const k = y * W + x;
      const dzdx = ((heights[k + 1] - heights[k - 1]) / (2 * cell)) * zf;
      const dzdy = ((heights[k + W] - heights[k - W]) / (2 * cell)) * zf;
      const slope = Math.atan(Math.hypot(dzdx, dzdy));
      slopeGrid[k] = Math.min(1, Math.hypot(dzdx, dzdy) / zf / 0.85);   // real rise over run, 1 = very steep
      const aspect = Math.atan2(dzdy, -dzdx);
      hill[k] = Math.max(0, Math.cos(zenith) * Math.cos(slope) + Math.sin(zenith) * Math.sin(slope) * Math.cos(azimuth - aspect));
      cavity[k] = Math.max(-1, Math.min(1, (heights[k] - blur[k]) / 160)); // negative in valleys, positive on ridges
    }
  }
  t.hill = hill;
  t.cavity = cavity;
  t.slope = slopeGrid;
}

// ------------------------------------------------------------------ base picture
const TINTS = {
  light: {
    land: [[0, [224, 229, 210]], [120, [214, 223, 195]], [400, [201, 213, 178]], [800, [190, 197, 162]], [1300, [177, 171, 142]],
      [1900, [168, 160, 134]], [2400, [222, 219, 208]], [3000, [247, 246, 242]]],
    sea: [[0, [150, 202, 214]], [-50, [128, 188, 204]], [-200, [92, 156, 184]], [-800, [54, 114, 156]], [-1800, [34, 80, 122]], [-2800, [22, 54, 92]]],
    shadeLand: [0.66, 1.2], shadeSea: [0.9, 1.1],
  },
  dark: {
    land: [[0, [46, 60, 62]], [400, [54, 67, 66]], [800, [64, 73, 68]], [1300, [80, 84, 77]], [2000, [102, 104, 98]], [2600, [150, 153, 151]], [3300, [208, 211, 211]]],
    sea: [[0, [24, 66, 86]], [-200, [18, 51, 74]], [-800, [13, 36, 59]], [-2800, [8, 21, 38]]],
    shadeLand: [0.58, 1.3], shadeSea: [0.9, 1.12],
  },
};

function colourAt(stops, e, out) {
  // stops are ordered by distance from sea level: for land ascending, for the sea descending
  const desc = stops[1][0] < stops[0][0];
  const x = desc ? -e : e;
  let i = 0;
  while (i < stops.length - 2 && (desc ? -stops[i + 1][0] : stops[i + 1][0]) < x) i += 1;
  const a = stops[i]; const b = stops[i + 1];
  const xa = desc ? -a[0] : a[0]; const xb = desc ? -b[0] : b[0];
  const f = Math.max(0, Math.min(1, (x - xa) / (xb - xa || 1)));
  out[0] = a[1][0] + (b[1][0] - a[1][0]) * f;
  out[1] = a[1][1] + (b[1][1] - a[1][1]) * f;
  out[2] = a[1][2] + (b[1][2] - a[1][2]) * f;
}

const cache = {};
const smooth = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const mix = (a, b, f) => a + (b - a) * f;
const ROCK = { light: [152, 146, 132], dark: [112, 115, 111] };
const GREEN = { light: [168, 196, 146], dark: [52, 72, 58] };

/** Tangent-space normal map of the relief at full grid resolution: the fine detail does not depend on the mesh. */
export function paintNormals(t) {
  cache.normals ??= (() => {
    const { W, H, heights } = t;
    const canvas = document.createElement("canvas");
    canvas.width = W; canvas.height = H;
    const ctx = canvas.getContext("2d");
    const image = ctx.createImageData(W, H);
    const cell = t.cellKm * 1000;
    const at = (x, y) => { const e = heights[Math.min(H - 1, Math.max(0, y)) * W + Math.min(W - 1, Math.max(0, x))]; return e >= 0 ? e : e * 0.16; };
    for (let y = 0; y < H; y += 1) {
      for (let x = 0; x < W; x += 1) {
        const sx = ((at(x + 1, y) - at(x - 1, y)) / (2 * cell)) * V_EXAG * 1.15;
        const sy = ((at(x, y + 1) - at(x, y - 1)) / (2 * cell)) * V_EXAG * 1.15;   // rows run southwards
        const inv = 1 / Math.hypot(sx, sy, 1);
        const p = (y * W + x) * 4;
        image.data[p] = (-sx * inv * 0.5 + 0.5) * 255; image.data[p + 1] = (sy * inv * 0.5 + 0.5) * 255; image.data[p + 2] = (inv * 0.5 + 0.5) * 255; image.data[p + 3] = 255;
      }
    }
    ctx.putImageData(image, 0, 0);
    return canvas;
  })();
  return cache.normals;
}

/** Canvas with the terrain painted for a theme ("light" | "dark"). Built once per theme and shared. */
export function paintBase(t, theme, size = 1536) {
  const key = `${theme}-${size}`;
  cache[key] ??= (() => {
    const tint = TINTS[theme];
    const TW = size;
    const TH = Math.round((size * t.H) / t.W);
    const canvas = document.createElement("canvas");
    canvas.width = TW; canvas.height = TH;
    const ctx = canvas.getContext("2d");
    const image = ctx.createImageData(TW, TH);
    const rgb = [0, 0, 0];
    const rock = ROCK[theme]; const green = GREEN[theme];
    for (let j = 0; j < TH; j += 1) {
      const v = j / (TH - 1);
      for (let i = 0; i < TW; i += 1) {
        const u = i / (TW - 1);
        const e = sample(t, t.heights, u, v);
        const land = e >= 0;
        colourAt(land ? tint.land : tint.sea, e, rgb);
        let r = rgb[0]; let g = rgb[1]; let b = rgb[2];
        const hs = sample(t, t.hill, u, v);
        const cv = sample(t, t.cavity, u, v);
        if (land) {
          const sl = sample(t, t.slope, u, v);
          const veg = smooth(-20, 80, e) * (1 - smooth(900, 1700, e)) * (1 - smooth(0.2, 0.55, sl)) * (0.35 + 0.35 * Math.max(0, -cv));   // lowland and valley floors turn green
          r = mix(r, green[0], veg); g = mix(g, green[1], veg); b = mix(b, green[2], veg);
          const bare = smooth(0.34, 0.8, sl) * (0.55 + 0.35 * smooth(300, 1500, e));                    // steep ground is rock
          r = mix(r, rock[0], bare); g = mix(g, rock[1], bare); b = mix(b, rock[2], bare);
        } else {
          const foam = smooth(-26, -0.5, e);                                                             // shallow coastal water is lighter
          const f = foam * (theme === "dark" ? 0.32 : 0.5);
          r = mix(r, 224, f); g = mix(g, 242, f); b = mix(b, 246, f);
        }
        const [lo, hi] = land ? tint.shadeLand : tint.shadeSea;
        let m = lo + (hi - lo) * Math.min(1, hs * 1.25);
        m *= 1 + (land ? 0.16 : 0.05) * cv;
        const p = (j * TW + i) * 4;
        image.data[p] = r * m; image.data[p + 1] = g * m; image.data[p + 2] = b * m; image.data[p + 3] = 255;
      }
    }
    ctx.putImageData(image, 0, 0);
    return canvas;
  })();
  return cache[key];
}
