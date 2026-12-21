// The 3D atlas: the real relief of Catalonia (WebGL), the 43 counties painted on it, one column per county whose height
// is the score, turbines and solar farms placed on the ground, rivers, city lights and a sun that follows the time of day.
// Same public surface as the old SVG scene (scene.js) so the views can use either.
import * as THREE from "/vendor/three/three.module.min.js";
import { OrbitControls } from "/vendor/three/OrbitControls.js";
import { NO_DATA_COLOUR, rampColour } from "./iso.js";
import { CITIES, RIVERS } from "./places.js";
import { loadTerrain, paintBase, paintNormals } from "./terrain-data.js";

const DEG = Math.PI / 180;
const COL_MAX = 27;                // column height (km on the model) for a score of 1
const hexRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));

export function webglAvailable() {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(canvas.getContext("webgl2"));
  } catch { return false; }
}

const SKY = {
  light: { morning: 0xd7e3ea, noon: 0xdde8ee, evening: 0xe8d8cd, night: 0x0e1a26 },
  dark: { morning: 0x0f1a22, noon: 0x0f1b24, evening: 0x181618, night: 0x070d14 },
};
const SUN = {
  morning: { dir: [-0.9, 0.5, 0.3], colour: 0xffd6a0, power: 2.1, sky: 0xbfd2e2, ground: 0x857c6c, hemi: 1.35, lights: 0.25 },
  noon: { dir: [0.25, 1, 0.45], colour: 0xfff4e0, power: 2.3, sky: 0xd2e1ee, ground: 0x7d7a6c, hemi: 1.4, lights: 0.1 },
  evening: { dir: [0.95, 0.4, 0.35], colour: 0xffb675, power: 2.1, sky: 0xdcc6c0, ground: 0x7a6c66, hemi: 1.25, lights: 0.55 },
  night: { dir: [0.2, 0.75, 0.5], colour: 0x8fb0ff, power: 0.7, sky: 0x1d2f4c, ground: 0x0a121c, hemi: 1.0, lights: 1 },
};

// -------------------------------------------------------------------------- geometry helpers
function inRing(ring, lon, lat) {
  let hit = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i, i += 1) {
    const [xi, yi] = ring[i]; const [xj, yj] = ring[j];
    if ((yi > lat) !== (yj > lat) && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) hit = !hit;
  }
  return hit;
}
const inPolygon = (poly, lon, lat) => inRing(poly[0], lon, lat) && !poly.slice(1).some((hole) => inRing(hole, lon, lat));

function edgeDistance(ring, lon, lat, kx, ky) {
  let best = Infinity;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i, i += 1) {
    const ax = ring[j][0] * kx; const ay = ring[j][1] * ky; const bx = ring[i][0] * kx; const by = ring[i][1] * ky;
    const px = lon * kx; const py = lat * ky;
    const dx = bx - ax; const dy = by - ay;
    const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1)));
    best = Math.min(best, Math.hypot(px - (ax + t * dx), py - (ay + t * dy)));
  }
  return best;
}

function prepareCounty(feature, T) {
  const g = feature.geometry;
  const polys = g.type === "MultiPolygon" ? g.coordinates : [g.coordinates];
  const rings = polys.map((poly) => poly.map((ring) => ring.slice(0, -1)));
  const outer = rings.map((poly) => poly[0]);
  let bbox = [Infinity, Infinity, -Infinity, -Infinity];
  outer.forEach((ring) => ring.forEach(([x, y]) => { bbox = [Math.min(bbox[0], x), Math.min(bbox[1], y), Math.max(bbox[2], x), Math.max(bbox[3], y)]; }));
  const areaOf = (ring) => Math.abs(ring.reduce((s, [x, y], i) => { const [x2, y2] = ring[(i + 1) % ring.length]; return s + (x * T.kmLon) * (y2 * T.kmLat) - (x2 * T.kmLon) * (y * T.kmLat); }, 0)) / 2;
  const areas = rings.map((poly) => areaOf(poly[0]));
  const main = areas.indexOf(Math.max(...areas));
  // the "pole": the point inside the biggest piece that is farthest from its edge (a good place for a label and a column)
  let pole = [0, 0]; let best = -1;
  const mb = rings[main][0].reduce((b, [x, y]) => [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)], [Infinity, Infinity, -Infinity, -Infinity]);
  for (let i = 0; i < 18; i += 1) {
    for (let j = 0; j < 18; j += 1) {
      const lon = mb[0] + ((i + 0.5) / 18) * (mb[2] - mb[0]); const lat = mb[1] + ((j + 0.5) / 18) * (mb[3] - mb[1]);
      if (!inPolygon(rings[main], lon, lat)) continue;
      const d = edgeDistance(rings[main][0], lon, lat, T.kmLon, T.kmLat);
      if (d > best) { best = d; pole = [lon, lat]; }
    }
  }
  const [px, pz] = T.toWorld(pole[0], pole[1]);
  return {
    code: feature.properties.code, name: feature.properties.name, rings, bbox, pole, x: px, z: pz,
    areaKm2: areas.reduce((a, b) => a + b, 0), radiusKm: best,
    v: 0, vt: null, rgb: hexRgb(NO_DATA_COLOUR), rgbT: hexRgb(NO_DATA_COLOUR), hover: 0, hoverT: 0, sel: 0, selT: 0, has: false,
  };
}

function mergeGeometries(list) {
  const pos = []; const nor = []; const idx = [];
  let base = 0;
  list.forEach((g) => {
    const geo = g.index ? g : g.toNonIndexed();
    const p = geo.attributes.position.array; const n = geo.attributes.normal.array;
    for (let i = 0; i < p.length; i += 1) { pos.push(p[i]); nor.push(n[i]); }
    if (geo.index) geo.index.array.forEach((k) => idx.push(k + base)); else for (let i = 0; i < p.length / 3; i += 1) idx.push(base + i);
    base += p.length / 3;
  });
  const out = new THREE.BufferGeometry();
  out.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  out.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
  out.setIndex(idx);
  return out;
}

let seeded = 1;
const rand = () => { seeded = (seeded * 16807) % 2147483647; return seeded / 2147483647; };

// ----------------------------------------------------------------------------------- scene
export async function createTerrainScene(host, geojson, {
  interactive = true, ambient = false, theme = "light", tod = "noon", pixelRatio = 1.75,
} = {}) {
  const T = await loadTerrain();
  host.classList.add("scene-host", "scene3d");
  const listeners = { select: [], hover: [], camera: [], update: [] };
  let destroyed = false;
  let themeName = theme;
  let todName = tod;

  // ---- renderer, camera, controls
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, pixelRatio));
  const el = renderer.domElement;
  el.className = "scene3d-canvas";
  host.appendChild(el);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(32, 1, 2, 3200);
  const controls = new OrbitControls(camera, el);
  Object.assign(controls, { enableDamping: true, dampingFactor: 0.09, screenSpacePanning: false, minDistance: 26, maxDistance: 720,
    minPolarAngle: 0.12, maxPolarAngle: 1.36, zoomToCursor: true, rotateSpeed: 0.7, panSpeed: 0.9, zoomSpeed: 0.9, enabled: interactive });
  controls.mouseButtons = { LEFT: THREE.MOUSE.PAN, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.ROTATE };
  controls.touches = { ONE: THREE.TOUCH.PAN, TWO: THREE.TOUCH.DOLLY_ROTATE };
  if (interactive) controls.listenToKeyEvents(host);

  // ---- lights
  const sun = new THREE.DirectionalLight(0xffffff, 2);
  const hemi = new THREE.HemisphereLight(0xffffff, 0x777777, 1.2);
  scene.add(sun, hemi);

  // ---- terrain mesh
  const SEG_X = 511;
  const SEG_Z = Math.round((SEG_X * T.H) / T.W);
  const geometry = new THREE.PlaneGeometry(T.widthKm, T.heightKm, SEG_X, SEG_Z);
  geometry.rotateX(-Math.PI / 2);
  const pos = geometry.attributes.position;
  for (let k = 0; k < pos.count; k += 1) {
    const ix = k % (SEG_X + 1); const iz = Math.floor(k / (SEG_X + 1));
    const gx = Math.min(T.W - 1, Math.round((ix / SEG_X) * (T.W - 1))); const gz = Math.min(T.H - 1, Math.round((iz / SEG_Z) * (T.H - 1)));
    pos.setY(k, T.yOf(T.heights[gz * T.W + gx]));
  }
  geometry.computeVertexNormals();
  const texSize = window.innerWidth < 900 ? 1536 : 2048;
  let base = paintBase(T, themeName, texSize);
  const compose = document.createElement("canvas");
  compose.width = base.width; compose.height = base.height;
  const cctx = compose.getContext("2d");
  const texture = new THREE.CanvasTexture(compose);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const normalTex = new THREE.CanvasTexture(paintNormals(T));
  normalTex.anisotropy = texture.anisotropy;
  const terrainMat = new THREE.MeshStandardMaterial({ map: texture, normalMap: normalTex, normalScale: new THREE.Vector2(1, 1), roughness: 0.93, metalness: 0 });
  const terrain = new THREE.Mesh(geometry, terrainMat);
  scene.add(terrain);

  // slab sides: a clean cut through the model
  const skirtMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, vertexColors: true });
  const skirtPositions = []; const skirtNormals = []; const skirtColours = [];
  const FLOOR = -4.2;
  const edge = (pts, nx, nz) => {
    for (let i = 0; i < pts.length - 1; i += 1) {
      const [x0, y0, z0] = pts[i]; const [x1, y1, z1] = pts[i + 1];
      skirtPositions.push(x0, y0, z0, x0, FLOOR, z0, x1, y1, z1, x1, y1, z1, x0, FLOOR, z0, x1, FLOOR, z1);
      for (let n = 0; n < 6; n += 1) skirtNormals.push(nx, 0, nz);
      const top = (y) => (y < -0.02 ? [0.36, 0.55, 0.66] : [0.74, 0.76, 0.7]);    // the cut shows the sea in blue and the land in stone
      const [t0, t1] = [top(y0), top(y1)]; const dark = [0.1, 0.14, 0.17];
      skirtColours.push(...t0, ...dark, ...t1, ...t1, ...dark, ...dark);
    }
  };
  const hx = T.widthKm / 2; const hz = T.heightKm / 2;
  const ground = (ix, iz) => T.yOf(T.heights[Math.min(T.H - 1, iz) * T.W + Math.min(T.W - 1, ix)]);
  const south = []; const north = []; const west = []; const east = [];
  for (let i = 0; i <= 160; i += 1) {
    const gx = Math.round((i / 160) * (T.W - 1)); const gz = Math.round((i / 160) * (T.H - 1));
    south.push([-hx + (gx / (T.W - 1)) * T.widthKm, ground(gx, T.H - 1), hz]);
    north.push([-hx + (gx / (T.W - 1)) * T.widthKm, ground(gx, 0), -hz]);
    west.push([-hx, ground(0, gz), -hz + (gz / (T.H - 1)) * T.heightKm]);
    east.push([hx, ground(T.W - 1, gz), -hz + (gz / (T.H - 1)) * T.heightKm]);
  }
  edge(south, 0, 1); edge(north.slice().reverse(), 0, -1); edge(west.slice().reverse(), -1, 0); edge(east, 1, 0);
  const skirtGeo = new THREE.BufferGeometry();
  skirtGeo.setAttribute("position", new THREE.Float32BufferAttribute(skirtPositions, 3));
  skirtGeo.setAttribute("normal", new THREE.Float32BufferAttribute(skirtNormals, 3));
  skirtGeo.setAttribute("color", new THREE.Float32BufferAttribute(skirtColours, 3));
  skirtMat.side = THREE.DoubleSide;
  scene.add(new THREE.Mesh(skirtGeo, skirtMat));
  const shadowTex = (() => {
    const c = document.createElement("canvas"); c.width = c.height = 128;
    const g = c.getContext("2d"); const grad = g.createRadialGradient(64, 64, 20, 64, 64, 64);
    grad.addColorStop(0, "rgba(0,0,0,.55)"); grad.addColorStop(0.6, "rgba(0,0,0,.2)"); grad.addColorStop(1, "rgba(0,0,0,0)");
    g.fillStyle = grad; g.fillRect(0, 0, 128, 128);
    return new THREE.CanvasTexture(c);
  })();
  const shadowPlate = new THREE.Mesh(new THREE.PlaneGeometry(T.widthKm * 1.5, T.heightKm * 1.5), new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false, opacity: 0.5 }));
  shadowPlate.rotation.x = -Math.PI / 2; shadowPlate.position.y = FLOOR - 0.15;
  scene.add(shadowPlate);

  // ---- counties
  const counties = geojson.features.map((f) => prepareCounty(f, T)).sort((a, b) => a.name.localeCompare(b.name, "ca"));
  const byCode = Object.fromEntries(counties.map((c) => [c.code, c]));
  const colGeo = new THREE.CylinderGeometry(1, 1, 1, 6, 1);
  colGeo.translate(0, 0.5, 0);
  const columns = new THREE.Group();
  scene.add(columns);
  counties.forEach((c) => {
    const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.34, metalness: 0.12, emissive: 0xffffff, emissiveIntensity: 0.32 });
    c.col = new THREE.Mesh(colGeo, mat);
    c.col.userData.code = c.code;
    c.base = T.groundY(c.x, c.z);
    const r = Math.max(1.5, Math.min(3.0, Math.sqrt(c.areaKm2) / 9.5));
    c.r = r;
    c.col.position.set(c.x, c.base - 0.2, c.z);
    c.col.scale.set(r, 0.01, r);
    c.col.rotation.y = Math.PI / 6;
    const halo = new THREE.Mesh(new THREE.RingGeometry(r * 1.5, r * 2.3, 36), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.0, depthWrite: false, blending: THREE.AdditiveBlending }));
    halo.rotation.x = -Math.PI / 2;
    halo.position.set(c.x, c.base + 0.12, c.z);
    c.halo = halo;
    columns.add(c.col, halo);
  });

  // ---- walls: a glowing curtain along each county border, as high as its score
  const wallVertex = "attribute float t; attribute float baseY; uniform float uH; varying float vT; void main(){ vT = t; vec3 p = position; p.y = baseY + t * uH; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0); }";
  const wallFragment = "uniform vec3 uColor; uniform float uA; varying float vT; void main(){ float a = mix(0.07, 0.6, pow(vT, 1.6)); float rim = smoothstep(0.94, 1.0, vT); gl_FragColor = vec4(mix(uColor, vec3(1.0), rim * 0.5), clamp((a + rim * 0.7) * uA, 0.0, 1.0)); gl_FragColor.rgb = pow(gl_FragColor.rgb, vec3(1.0 / 2.2)); }";
  counties.forEach((c) => {
    const verts = []; const ts = []; const bases = []; const idx = [];
    c.rings.forEach((poly) => poly.forEach((ring) => {
      const pts = [];
      for (let i = 0; i < ring.length; i += 1) {
        const [a, b] = [ring[i], ring[(i + 1) % ring.length]];
        const [ax, az] = T.toWorld(a[0], a[1]); const [bx, bz] = T.toWorld(b[0], b[1]);
        const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / 1.6));
        for (let k = 0; k < n; k += 1) pts.push([ax + ((bx - ax) * k) / n, az + ((bz - az) * k) / n]);
      }
      const start = verts.length / 3;
      pts.forEach(([x, z], i) => {
        const y = T.groundY(x, z);
        verts.push(x, y, z, x, y, z); ts.push(0, 1); bases.push(y, y);
        const k = start + i * 2; const nxt = start + ((i + 1) % pts.length) * 2;
        idx.push(k, k + 1, nxt, k + 1, nxt + 1, nxt);
      });
    }));
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(verts, 3));
    g.setAttribute("t", new THREE.Float32BufferAttribute(ts, 1));
    g.setAttribute("baseY", new THREE.Float32BufferAttribute(bases, 1));
    g.setIndex(idx);
    c.wallMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, vertexShader: wallVertex, fragmentShader: wallFragment,
      uniforms: { uH: { value: 0.01 }, uColor: { value: new THREE.Color(0xffffff) }, uA: { value: 0.7 } } });
    c.wall = new THREE.Mesh(g, c.wallMat);
    c.wall.frustumCulled = false; c.wall.renderOrder = 3;
    scene.add(c.wall);
  });

  // ---- glyphs: turbines and solar farms placed inside each county
  const MAX_T = 6; const FARMS = 3;
  counties.forEach((c) => {
    seeded = 7 + Number(c.code) * 131;
    c.spots = [];
    for (let tries = 0; tries < 400 && c.spots.length < MAX_T + FARMS; tries += 1) {
      const lon = c.bbox[0] + rand() * (c.bbox[2] - c.bbox[0]); const lat = c.bbox[1] + rand() * (c.bbox[3] - c.bbox[1]);
      if (!c.rings.some((poly) => inPolygon(poly, lon, lat))) continue;
      const [x, z] = T.toWorld(lon, lat);
      if (Math.hypot(x - c.x, z - c.z) < c.r * 2.4) continue;
      if (c.spots.some(([sx, sz]) => Math.hypot(sx - x, sz - z) < 9)) continue;
      c.spots.push([x, z, T.groundY(x, z)]);
    }
    c.turbines = c.spots.slice(0, MAX_T); c.farms = c.spots.slice(MAX_T, MAX_T + FARMS);
    c.turbineN = 0; c.turbineS = 0; c.farmN = 0; c.farmS = 0;
  });
  const towerGeo = new THREE.CylinderGeometry(0.1, 0.19, 3.4, 8); towerGeo.translate(0, 1.7, 0);
  const blade = (angle) => { const g = new THREE.BoxGeometry(0.2, 2.2, 0.06); g.translate(0, 1.15, 0); g.rotateZ(angle); return g; };
  const rotorGeo = mergeGeometries([blade(0), blade((2 * Math.PI) / 3), blade((4 * Math.PI) / 3)]);
  const hubGeo = new THREE.SphereGeometry(0.28, 10, 8);
  const turbineMat = new THREE.MeshStandardMaterial({ color: 0xf4f7f8, roughness: 0.45 });
  const towers = new THREE.InstancedMesh(towerGeo, turbineMat, counties.length * MAX_T);
  const rotors = new THREE.InstancedMesh(rotorGeo, turbineMat, counties.length * MAX_T);
  const hubs = new THREE.InstancedMesh(hubGeo, turbineMat, counties.length * MAX_T);
  const panelGeo = new THREE.BoxGeometry(2.6, 0.12, 1.5);
  const panelMat = new THREE.MeshStandardMaterial({ color: 0x1d3a66, roughness: 0.3, metalness: 0.55, emissive: 0x16345c, emissiveIntensity: 0.5 });
  const panels = new THREE.InstancedMesh(panelGeo, panelMat, counties.length * FARMS * 4);
  [towers, rotors, hubs, panels].forEach((m) => { m.frustumCulled = false; scene.add(m); });
  const yaw = -0.4;                                     // the rotors face the north-west wind
  const dummy = new THREE.Object3D();
  let glyphsDirty = true;
  function layoutGlyphs() {
    let ti = 0; let pi = 0;
    counties.forEach((c) => {
      for (let k = 0; k < MAX_T; k += 1) {
        const on = k < c.turbineN && c.turbines[k];
        const [x, z, y] = c.turbines[k] || [0, 0, 0];
        dummy.position.set(x, y, z); dummy.rotation.set(0, yaw, 0); dummy.scale.setScalar(on ? c.turbineS : 0.0001); dummy.updateMatrix();
        towers.setMatrixAt(ti, dummy.matrix);
        c.turbineSlots = c.turbineSlots || [];
        c.turbineSlots[k] = ti; ti += 1;
      }
      for (let f = 0; f < FARMS; f += 1) {
        const farm = c.farms[f];
        for (let q = 0; q < 4; q += 1) {
          const on = farm && f < c.farmN;
          const [x, z, y] = farm || [0, 0, 0];
          dummy.position.set(x + (q % 2) * 3.2 - 1.6, y + 0.55, z + Math.floor(q / 2) * 2.2 - 1.1);
          dummy.rotation.set(-0.42, 0.25, 0); dummy.scale.setScalar(on ? c.farmS : 0.0001); dummy.updateMatrix();
          panels.setMatrixAt(pi, dummy.matrix); pi += 1;
        }
      }
    });
    towers.instanceMatrix.needsUpdate = true; panels.instanceMatrix.needsUpdate = true;
    glyphsDirty = false;
  }
  const spin = new THREE.Object3D();
  function spinRotors(time) {
    counties.forEach((c) => {
      for (let k = 0; k < MAX_T; k += 1) {
        const [x, z, y] = c.turbines[k] || [0, 0, 0];
        const on = k < c.turbineN && c.turbines[k];
        const s = on ? c.turbineS : 0.0001;
        spin.position.set(x, y + 3.4 * s, z); spin.rotation.set(0, yaw, time * (1.1 + (k % 3) * 0.25) + k, "YXZ");
        spin.scale.setScalar(s); spin.updateMatrix();
        const i = c.turbineSlots?.[k]; if (i === undefined) continue;
        rotors.setMatrixAt(i, spin.matrix);
        spin.rotation.set(0, yaw, 0); spin.updateMatrix(); hubs.setMatrixAt(i, spin.matrix);
      }
    });
    rotors.instanceMatrix.needsUpdate = true; hubs.instanceMatrix.needsUpdate = true;
  }

  // ---- rivers (flowing dashes draped on the ground) and city lights
  const riverMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    uniforms: { uTime: { value: 0 }, uOpacity: { value: 0.4 }, uColor: { value: new THREE.Color(0x7cc8ff) } },
    vertexShader: "attribute float along; varying float vU; void main(){ vU = along; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }",
    fragmentShader: "uniform float uTime; uniform float uOpacity; uniform vec3 uColor; varying float vU; void main(){ float f = fract(vU / 14.0 - uTime * 0.28); float a = smoothstep(0.0,0.18,f) * smoothstep(0.78,0.42,f); gl_FragColor = vec4(uColor, (0.38 + 0.62 * a) * uOpacity); gl_FragColor.rgb = pow(gl_FragColor.rgb, vec3(1.0 / 2.2)); }",
  });
  const riverGroup = new THREE.Group();
  RIVERS.forEach((river) => {
    const pts = [];
    for (let i = 0; i < river.pts.length - 1; i += 1) {
      const [a, b] = [river.pts[i], river.pts[i + 1]];
      const n = Math.max(2, Math.ceil(Math.hypot((b[0] - a[0]) * T.kmLon, (b[1] - a[1]) * T.kmLat) / 3));
      for (let k = 0; k < n; k += 1) pts.push(T.toWorld(a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n));
    }
    pts.push(T.toWorld(...river.pts[river.pts.length - 1]));
    const width = 0.5 + river.flow * 0.55;
    const vertices = []; const along = []; const index = [];
    let dist = 0;
    pts.forEach(([x, z], i) => {
      const [nx, nz] = pts[Math.min(pts.length - 1, i + 1)]; const [px, pz] = pts[Math.max(0, i - 1)];
      const dx = nx - px; const dz = nz - pz; const len = Math.hypot(dx, dz) || 1;
      const ox = (-dz / len) * width; const oz = (dx / len) * width;
      const y = T.groundY(x, z) + 0.3;
      if (i) dist += Math.hypot(x - pts[i - 1][0], z - pts[i - 1][1]);
      vertices.push(x + ox, y, z + oz, x - ox, y, z - oz); along.push(dist, dist);
      if (i) { const k = i * 2; index.push(k - 2, k - 1, k, k - 1, k + 1, k); }
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
    g.setAttribute("along", new THREE.Float32BufferAttribute(along, 1));
    g.setIndex(index);
    const mesh = new THREE.Mesh(g, riverMat);
    mesh.frustumCulled = false;
    riverGroup.add(mesh);
  });
  scene.add(riverGroup);

  const glow = (() => {
    const c = document.createElement("canvas"); c.width = c.height = 64;
    const g = c.getContext("2d"); const grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grad.addColorStop(0, "rgba(255,236,170,1)"); grad.addColorStop(0.3, "rgba(255,200,110,.55)"); grad.addColorStop(1, "rgba(255,180,80,0)");
    g.fillStyle = grad; g.fillRect(0, 0, 64, 64);
    return new THREE.CanvasTexture(c);
  })();
  const cityGeo = new THREE.BufferGeometry();
  const cityPos = []; const citySize = [];
  CITIES.forEach((city) => { const [x, z] = T.toWorld(...city.at); cityPos.push(x, T.groundY(x, z) + 0.6, z); citySize.push(city.size); });
  cityGeo.setAttribute("position", new THREE.Float32BufferAttribute(cityPos, 3));
  const cityMat = new THREE.PointsMaterial({ map: glow, size: 22, sizeAttenuation: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.1 });
  const cityLights = new THREE.Points(cityGeo, cityMat);
  scene.add(cityLights);

  // ---- labels (HTML on top of the canvas)
  const labelLayer = document.createElement("div");
  labelLayer.className = "m3-labels";
  host.appendChild(labelLayer);
  counties.forEach((c) => {
    c.label = document.createElement("div");
    c.label.className = "m3-label";
    c.label.innerHTML = `<b>${c.name}</b><span></span>`;
    labelLayer.appendChild(c.label);
  });

  const GEO = [["França", 2.1, 43.3], ["Andorra", 1.58, 42.54], ["Aragó", -0.3, 41.9], ["País Valencià", -0.25, 40.05], ["Mar Mediterrània", 3.85, 40.95]];
  const geo = GEO.map(([name, lon, lat]) => {
    const node = document.createElement("div");
    node.className = `m3-geo${name === "Andorra" ? " tiny" : ""}${name.startsWith("Mar") ? " sea" : ""}`;
    node.textContent = name;
    labelLayer.appendChild(node);
    const [x, z] = T.toWorld(lon, lat);
    return { node, x, z, y: T.groundY(x, z) + 0.8 };
  });

  // ---- paint: base picture + county colours + outlines, redrawn only when something changes
  let paintDirty = true;
  let tech = "all";
  const project = (lon, lat) => [((lon - T.meta.lon0) / (T.meta.lon1 - T.meta.lon0)) * compose.width, ((T.meta.lat1 - lat) / (T.meta.lat1 - T.meta.lat0)) * compose.height];
  const countyPath = (c) => {
    const path = new Path2D();
    c.rings.forEach((poly) => poly.forEach((ring) => { ring.forEach(([lon, lat], i) => { const [px, py] = project(lon, lat); if (i) path.lineTo(px, py); else path.moveTo(px, py); }); path.closePath(); }));
    return path;
  };
  counties.forEach((c) => { c.path = countyPath(c); });
  const outsidePath = new Path2D();
  outsidePath.rect(0, 0, compose.width, compose.height);
  counties.forEach((c) => outsidePath.addPath(c.path));
  function paint() {
    const dark = themeName === "dark";
    cctx.globalAlpha = 1;
    cctx.drawImage(base, 0, 0);
    // everything that is not Catalonia loses its colour and is veiled, so the 43 counties stand out
    cctx.save();
    cctx.clip(outsidePath, "evenodd");
    cctx.globalCompositeOperation = "saturation";
    cctx.globalAlpha = 0.93; cctx.fillStyle = "#808080";
    cctx.fillRect(0, 0, compose.width, compose.height);
    cctx.globalCompositeOperation = "source-over"; cctx.globalAlpha = 1;
    cctx.fillStyle = dark ? "rgba(6,12,18,.4)" : "rgba(244,246,243,.34)";
    cctx.fillRect(0, 0, compose.width, compose.height);
    cctx.restore();
    const anySel = counties.some((c) => c.sel > 0.01);
    counties.forEach((c) => {
      const lift = Math.max(c.hover * 0.6, c.sel);
      const [r, g, b] = c.rgb;
      const alpha = (c.has ? 0.72 : 0.38) * (anySel && c.sel < 0.5 ? 0.86 : 1) + lift * 0.2;
      cctx.fillStyle = `rgba(${Math.round(r + (255 - r) * lift * 0.18)},${Math.round(g + (255 - g) * lift * 0.18)},${Math.round(b + (255 - b) * lift * 0.18)},${Math.min(0.95, alpha)})`;
      cctx.fill(c.path, "evenodd");
    });
    cctx.lineJoin = "round";
    cctx.strokeStyle = dark ? "rgba(235,244,248,.62)" : "rgba(255,255,255,.9)";
    cctx.lineWidth = 2.2;
    counties.forEach((c) => cctx.stroke(c.path));
    // the outer border of Catalonia: a halo and a crisp line, only on the outside
    cctx.save();
    cctx.clip(outsidePath, "evenodd");
    cctx.strokeStyle = dark ? "rgba(252,221,9,.3)" : "rgba(255,255,255,.8)"; cctx.lineWidth = 18;
    counties.forEach((c) => cctx.stroke(c.path));
    cctx.strokeStyle = dark ? "rgba(252,221,9,.95)" : "rgba(20,35,44,.78)"; cctx.lineWidth = 5.5;
    counties.forEach((c) => cctx.stroke(c.path));
    cctx.restore();
    counties.filter((c) => c.hover > 0.05 || c.sel > 0.05).forEach((c) => {
      cctx.strokeStyle = dark ? "#fcdd09" : "#14232c";
      cctx.globalAlpha = Math.min(1, Math.max(c.hover * 0.8, c.sel));
      cctx.lineWidth = 3.6;
      cctx.stroke(c.path);
    });
    cctx.globalAlpha = 1;
    texture.needsUpdate = true;
    paintDirty = false;
  }

  // ---- time of day and theme
  const target = { sun: new THREE.Vector3(), sunColour: new THREE.Color(), power: 2, sky: new THREE.Color(), ground: new THREE.Color(), hemi: 1, bg: new THREE.Color(), lights: 0.1 };
  const live = { sun: new THREE.Vector3(0, 1, 0), sunColour: new THREE.Color(), power: 2, sky: new THREE.Color(), ground: new THREE.Color(), hemi: 1, bg: new THREE.Color(), lights: 0.1 };
  function applyPreset(instant = false) {
    const p = SUN[todName];
    target.sun.set(...p.dir).normalize();
    target.sunColour.set(p.colour); target.power = p.power * (themeName === "dark" ? 0.9 : 1);
    target.sky.set(p.sky); target.ground.set(p.ground); target.hemi = p.hemi * (themeName === "dark" ? 0.8 : 1);
    target.bg.set(SKY[themeName][todName]); target.lights = themeName === "dark" ? Math.max(p.lights, 0.45) : p.lights;
    if (instant) { live.sun.copy(target.sun); live.sunColour.copy(target.sunColour); live.power = target.power; live.sky.copy(target.sky); live.ground.copy(target.ground); live.hemi = target.hemi; live.bg.copy(target.bg); live.lights = target.lights; }
    skirtMat.color.set(themeName === "dark" ? 0x6f8791 : 0xffffff);
  }
  function stepLights(k) {
    live.sun.lerp(target.sun, k).normalize(); live.sunColour.lerp(target.sunColour, k); live.power += (target.power - live.power) * k;
    live.sky.lerp(target.sky, k); live.ground.lerp(target.ground, k); live.hemi += (target.hemi - live.hemi) * k; live.bg.lerp(target.bg, k); live.lights += (target.lights - live.lights) * k;
    sun.color.copy(live.sunColour); sun.intensity = live.power; sun.position.copy(live.sun).multiplyScalar(900);
    hemi.color.copy(live.sky); hemi.groundColor.copy(live.ground); hemi.intensity = live.hemi;
    scene.background = live.bg; renderer.setClearColor(live.bg);
    host.style.setProperty("--sky", `#${live.bg.getHexString()}`);
    cityMat.opacity = live.lights;
  }
  applyPreset(true);

  // ---- camera helpers
  const view = { insetL: 0, insetR: 0 };
  const tmp = new THREE.Vector3();
  const sph = new THREE.Spherical();
  const mapCentre = (() => { const [x, z] = T.toWorld(1.75, 41.7); return new THREE.Vector3(x, 0, z); })();
  function layoutCamera() {
    const w = host.clientWidth || 1; const h = host.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.setViewOffset(w, h, -(view.insetL - view.insetR) / 2, 0, w, h);
    camera.updateProjectionMatrix();
  }
  function placeCamera(centre, dist, polar, azimuth) {
    controls.target.copy(centre);
    camera.position.set(centre.x + dist * Math.sin(polar) * Math.sin(azimuth), centre.y + dist * Math.cos(polar), centre.z + dist * Math.sin(polar) * Math.cos(azimuth));
    camera.lookAt(centre);
    controls.update();
  }
  function fitDistance(fill = 0.92, polar = 0.9) {
    const w = Math.max(200, host.clientWidth - view.insetL - view.insetR); const h = host.clientHeight || 1;
    const k = 2 * Math.tan((camera.fov * DEG) / 2);
    const dV = (262 * Math.cos(polar) + 42 * Math.sin(polar)) / k;
    const dW = 272 / (k * (w / h));
    return Math.max(dV, dW) / fill;
  }
  let tween = null;
  function flyTo({ centre, dist, polar, azimuth }, ms = 900) {
    tmp.copy(camera.position).sub(controls.target);
    sph.setFromVector3(tmp);
    const trip = controls.target.distanceTo(centre ?? controls.target);
    ms += Math.min(700, trip * 2.6);
    tween = { t0: performance.now(), ms, bump: Math.min(160, trip * 0.5), from: { c: controls.target.clone(), d: sph.radius, p: sph.phi, a: sph.theta },
      to: { c: centre ?? controls.target.clone(), d: dist ?? sph.radius, p: polar ?? sph.phi, a: azimuth ?? sph.theta } };
  }
  const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - ((-2 * t + 2) ** 3) / 2);
  function stepTween(now) {
    if (!tween) return;
    const t = Math.min(1, (now - tween.t0) / tween.ms); const e = ease(t);
    const lerp = (a, b) => a + (b - a) * e;
    tmp.lerpVectors(tween.from.c, tween.to.c, e);
    // shortest way round for the azimuth
    let da = tween.to.a - tween.from.a; da = Math.atan2(Math.sin(da), Math.cos(da));
    placeCamera(tmp, lerp(tween.from.d, tween.to.d) + Math.sin(Math.PI * e) * tween.bump, lerp(tween.from.p, tween.to.p), tween.from.a + da * e);
    if (t >= 1) tween = null;
  }

  // ---- picking
  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  const rayFrom = (event) => { const r = el.getBoundingClientRect(); ndc.set(((event.clientX - r.left) / r.width) * 2 - 1, -((event.clientY - r.top) / r.height) * 2 + 1); ray.setFromCamera(ndc, camera); };
  function pickGround() {
    const o = ray.ray.origin; const d = ray.ray.direction;
    let tmin = 0; let tmax = 5000;
    [["x", -T.widthKm / 2, T.widthKm / 2], ["y", -4.5, 9], ["z", -T.heightKm / 2, T.heightKm / 2]].forEach(([axis, lo, hi]) => {
      const di = d[axis]; const oi = o[axis];
      if (Math.abs(di) < 1e-9) { if (oi < lo || oi > hi) tmax = -1; return; }
      const a = (lo - oi) / di; const b = (hi - oi) / di;
      tmin = Math.max(tmin, Math.min(a, b)); tmax = Math.min(tmax, Math.max(a, b));
    });
    if (tmax < tmin) return null;
    const step = 1.1;
    let prev = tmin;
    for (let t = tmin; t <= tmax; t += step) {
      const x = o.x + d.x * t; const y = o.y + d.y * t; const z = o.z + d.z * t;
      if (y <= T.groundY(x, z)) {
        let a = prev; let b = t;
        for (let i = 0; i < 9; i += 1) { const m = (a + b) / 2; if (o.y + d.y * m <= T.groundY(o.x + d.x * m, o.z + d.z * m)) b = m; else a = m; }
        const tt = (a + b) / 2;
        return { x: o.x + d.x * tt, z: o.z + d.z * tt, t: tt };
      }
      prev = t;
    }
    return null;
  }
  function countyAt(lon, lat) {
    return counties.find((c) => lon >= c.bbox[0] && lon <= c.bbox[2] && lat >= c.bbox[1] && lat <= c.bbox[3] && c.rings.some((poly) => inPolygon(poly, lon, lat))) || null;
  }
  function pick(event) {
    rayFrom(event);
    const hit = ray.intersectObjects(columns.children.filter((m) => m.userData.code && m.scale.y > 0.2), false)[0];
    const ground = pickGround();
    if (hit && (!ground || hit.distance < ground.t + 1)) return byCode[hit.object.userData.code];
    if (!ground) return null;
    const [lon, lat] = T.toLonLat(ground.x, ground.z);
    return countyAt(lon, lat);
  }

  // ---- interaction
  let hovered = null; let selected = null; let down = null;
  const emit = (name, ...args) => listeners[name].forEach((fn) => fn(...args));
  function setHover(c, event) {
    if (c === hovered) { if (c && event) emit("hover", c, event); return; }
    if (hovered) hovered.hoverT = 0;
    hovered = c;
    if (c) c.hoverT = 1;
    el.style.cursor = c ? "pointer" : "";
    emit("hover", c, event);
  }
  if (interactive) {
    el.addEventListener("pointerdown", (event) => { down = { x: event.clientX, y: event.clientY }; tween = null; host.classList.add("dragging"); });
    el.addEventListener("pointermove", (event) => { if (event.buttons === 0) setHover(pick(event), event); else if (hovered) setHover(null); });
    el.addEventListener("pointerleave", () => setHover(null));
    el.addEventListener("pointerup", (event) => {
      host.classList.remove("dragging");
      if (down && Math.hypot(event.clientX - down.x, event.clientY - down.y) < 5) api.select(pick(event)?.code ?? null);
      down = null;
    });
    host.addEventListener("keydown", (event) => {
      if (event.key === "Escape") api.select(null);
      else if (event.key === "0") api.fit(true);
      else if (event.key === "+" || event.key === "=") api.zoomBy(1.3);
      else if (event.key === "-") api.zoomBy(1 / 1.3);
    });
  }
  controls.addEventListener("change", () => emit("camera", camera));

  // ---- labels each frame
  const v3 = new THREE.Vector3();
  const showLabel = (c) => c.leader || c === hovered || c === selected;
  function placeLabels() {
    const w = host.clientWidth; const h = host.clientHeight;
    const far = Math.max(0, Math.min(1, (camera.position.distanceTo(controls.target) - 150) / 140));
    geo.forEach((g) => {
      v3.set(g.x, g.y, g.z).project(camera);
      const visible = v3.z < 1 && Math.abs(v3.x) < 1.05 && Math.abs(v3.y) < 1.05;
      g.node.style.opacity = visible ? String(far * 0.8) : "0";
      g.node.style.transform = `translate(${((v3.x + 1) / 2) * w}px, ${((1 - v3.y) / 2) * h}px) translate(-50%, -50%)`;
    });
    counties.forEach((c) => {
      const on = showLabel(c) && c.has;
      if (!on) { if (c.label.dataset.on) { c.label.style.opacity = "0"; c.label.dataset.on = ""; } return; }
      v3.set(c.x, c.base + c.h + 1.2, c.z).project(camera);
      const visible = v3.z < 1 && Math.abs(v3.x) < 1.1 && Math.abs(v3.y) < 1.1;
      c.label.style.opacity = visible ? "1" : "0";
      c.label.dataset.on = visible ? "1" : "";
      c.label.style.transform = `translate(${((v3.x + 1) / 2) * w}px, ${((1 - v3.y) / 2) * h}px) translate(-50%, -100%)`;
      c.label.classList.toggle("is-sel", c === selected);
    });
  }

  // ---- frame loop
  let raf = 0; let last = performance.now(); let clockT = 0;
  function clampTarget() {
    const t = controls.target;
    const mx = T.widthKm / 2 - 18; const mz = T.heightKm / 2 - 18;
    const cx = Math.max(-mx, Math.min(mx, t.x)); const cz = Math.max(-mz, Math.min(mz, t.z));
    if (cx !== t.x || cz !== t.z) { camera.position.x += cx - t.x; camera.position.z += cz - t.z; t.x = cx; t.z = cz; }
  }
  function frame(now) {
    if (destroyed) return;
    raf = requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000); last = now; clockT += dt;
    const k = 1 - Math.exp(-dt * 6);
    let moving = false;
    counties.forEach((c) => {
      if (c.hold > 0) { c.hold -= dt; moving = true; } else {
        const goal = c.vt === null ? 0 : c.vt;
        const dv = goal - c.v;
        if (Math.abs(dv) > 0.0008) { c.v += dv * (1 - Math.exp(-dt * 4.2)); moving = true; } else c.v = goal;
        for (let i = 0; i < 3; i += 1) { const d = c.rgbT[i] - c.rgb[i]; if (Math.abs(d) > 0.4) { c.rgb[i] += d * k; moving = true; } else c.rgb[i] = c.rgbT[i]; }
      }
      const dh = c.hoverT - c.hover; if (Math.abs(dh) > 0.01) { c.hover += dh * (1 - Math.exp(-dt * 12)); moving = true; } else c.hover = c.hoverT;
      const ds = c.selT - c.sel; if (Math.abs(ds) > 0.01) { c.sel += ds * (1 - Math.exp(-dt * 9)); moving = true; } else c.sel = c.selT;
      const ts = c.turbineT ?? 0; if (Math.abs(ts - c.turbineS) > 0.01) { c.turbineS += (ts - c.turbineS) * k; glyphsDirty = true; } else if (c.turbineS !== ts) { c.turbineS = ts; glyphsDirty = true; }
      const fs = c.farmT ?? 0; if (Math.abs(fs - c.farmS) > 0.01) { c.farmS += (fs - c.farmS) * k; glyphsDirty = true; } else if (c.farmS !== fs) { c.farmS = fs; glyphsDirty = true; }
      // column
      c.h = c.has ? Math.max(0.7, c.v * COL_MAX) : 0.01;
      const pulse = c.sel > 0.5 ? 1 + Math.sin(clockT * 3.2) * 0.04 : 1;
      c.col.scale.set(c.r * pulse, c.h, c.r * pulse);
      c.col.visible = c.has;
      const colour = `rgb(${Math.round(c.rgb[0])},${Math.round(c.rgb[1])},${Math.round(c.rgb[2])})`;
      if (c.colourCache !== colour) {
        c.col.material.color.set(colour); c.col.material.emissive.set(colour); c.halo.material.color.set(colour); c.wallMat.uniforms.uColor.value.set(colour); c.colourCache = colour;
      }
      c.col.material.emissiveIntensity = 0.28 + Math.max(c.hover * 0.45, c.sel * 0.55);
      c.wallMat.uniforms.uH.value = c.has ? Math.max(0.8, c.v * COL_MAX * 0.86) : 0.01;
      c.wallMat.uniforms.uA.value = 0.6 + Math.max(c.hover * 0.4, c.sel * 0.4);
      c.wall.visible = c.has;
      c.halo.material.opacity = c.has ? Math.max(c.hover * 0.55, c.sel * (0.55 + 0.25 * Math.sin(clockT * 3.2)), 0.14) : 0;
    });
    if (moving) paintDirty = true;
    if (paintDirty) paint();
    if (glyphsDirty) layoutGlyphs();
    spinRotors(clockT);
    riverMat.uniforms.uTime.value = clockT;
    stepLights(1 - Math.exp(-dt * 3.2));
    stepTween(now);
    if (ambient) {
      const az = Math.sin(clockT / 14) * 0.22;
      tmp.copy(camera.position).sub(controls.target); sph.setFromVector3(tmp);
      placeCamera(controls.target, sph.radius, sph.phi, az);
    } else { controls.update(); clampTarget(); }
    placeLabels();
    renderer.render(scene, camera);
  }

  // ----------------------------------------------------------------------------- public surface
  const api = {
    renderer, camera, controls, counties, inset: 0, insetRight: 0, T,
    on(name, fn) { listeners[name].push(fn); },

    /** values: {code: 0..1 | null}; glyphs: {code: "solar" | "wind" | "hydro"} */
    setValues(values, { tech: techName = "all", glyphs = {}, animate = true } = {}) {
      tech = techName;
      const xs = counties.map((c) => c.x); const minX = Math.min(...xs); const spanX = Math.max(...xs) - minX || 1;
      counties.forEach((c) => {
        c.hold = animate ? ((c.x - minX) / spanX) * 0.4 : 0;     // a wave from west to east
        const value = values[c.code] ?? null;
        c.has = value !== null;
        c.vt = value;
        if (!animate) c.v = value ?? 0;
        c.rgbT = hexRgb(value === null ? NO_DATA_COLOUR : rampColour(tech, value));
        if (!animate) c.rgb = c.rgbT.slice();
        const kind = glyphs[c.code];
        c.turbineN = kind === "wind" && c.has ? Math.max(1, Math.round(value * MAX_T)) : 0;
        c.turbineT = c.turbineN ? 1.45 : 0;
        c.farmN = kind === "solar" && c.has ? Math.max(1, Math.round(value * FARMS)) : 0;
        c.farmT = c.farmN ? 1.35 : 0;
        if (!animate) { c.turbineS = c.turbineT; c.farmS = c.farmT; }
        c.sum = value;
      });
      riverMat.uniforms.uOpacity.value = tech === "hydro" ? 1 : 0.4;
      paintDirty = true; glyphsDirty = true;
      emit("update", counties);
    },

    /** The five best counties always carry their name. */
    setLeaders(codes) { counties.forEach((c) => { c.leader = codes.has(c.code); }); },
    setLabelText(fn) { counties.forEach((c) => { c.label.lastElementChild.textContent = fn(c) ?? ""; }); },

    select(code) {
      const c = code ? byCode[code] : null;
      if (c === selected && c) return;
      if (selected) selected.selT = 0;
      selected = c;
      if (c) c.selT = 1;
      emit("select", c);
    },

    flyToCounty(code, zoom = 1.2) {
      const c = byCode[code];
      if (!c) return;
      const centre = new THREE.Vector3(c.x, c.base + 2, c.z);
      flyTo({ centre, dist: Math.max(110, 250 / zoom), polar: 0.86 }, 1000);
    },
    focusInstantly(code, dist) {
      const c = byCode[code];
      if (c) placeCamera(new THREE.Vector3(c.x, c.base + 2, c.z), dist ?? Math.max(78, Math.sqrt(c.areaKm2) * 3.8), 0.92, 0);
    },
    fit(animate = true, polar = 0.84, fill = 1.0) {
      const goal = { centre: mapCentre.clone(), dist: fitDistance(fill, polar), polar, azimuth: 0 };
      if (animate) flyTo(goal, 900); else { tween = null; placeCamera(goal.centre, goal.dist, polar, 0); }
    },
    setInsets(left, right) { view.insetL = left; view.insetR = right; api.inset = left; api.insetRight = right; layoutCamera(); },
    zoomBy(factor) { tmp.copy(camera.position).sub(controls.target); sph.setFromVector3(tmp); flyTo({ dist: Math.max(controls.minDistance, Math.min(controls.maxDistance, sph.radius / factor)) }, 350); },
    resetNorth() { tmp.copy(camera.position).sub(controls.target); sph.setFromVector3(tmp); flyTo({ azimuth: 0 }, 600); },
    tilt(flat) { flyTo({ polar: flat ? 0.14 : 0.9 }, 700); },
    get azimuth() { tmp.copy(camera.position).sub(controls.target); sph.setFromVector3(tmp); return sph.theta; },
    setTimeOfDay(name) { todName = SUN[name] ? name : "noon"; host.dataset.tod = todName; applyPreset(false); },
    setTheme(name) {
      themeName = name === "dark" ? "dark" : "light";
      base = paintBase(T, themeName, texSize);
      paintDirty = true; applyPreset(false);
    },
    get timeOfDay() { return todName; },
    get selected() { return selected?.code ?? null; },
    destroy() {
      destroyed = true;
      cancelAnimationFrame(raf);
      resizeObserver.disconnect();
      controls.dispose();
      scene.traverse((o) => { o.geometry?.dispose?.(); const m = o.material; (Array.isArray(m) ? m : m ? [m] : []).forEach((x) => { x.map?.dispose?.(); x.dispose?.(); }); });
      texture.dispose(); glow.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      el.remove(); labelLayer.remove();
      host.classList.remove("scene-host", "scene3d", "dragging");
    },
  };

  const resizeObserver = new ResizeObserver(() => { if (!destroyed) layoutCamera(); });
  resizeObserver.observe(host);
  layoutCamera();
  if (ambient) host.style.pointerEvents = "none";
  api.fit(false);
  host.dataset.tod = todName;
  raf = requestAnimationFrame(frame);
  return api;
}
