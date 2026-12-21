// Entra i registra't: el diorama de fons i una sola targeta, amb la senyera a dalt.
import { api, caDetail, session } from "../api.js";
import { flagBand } from "../brand.js";
import { icon } from "../icons.js";
import { createScene } from "../scene.js";
import { createTerrainScene, webglAvailable } from "../terrain3d.js";
import { onTheme, theme } from "../theme.js";
import { $, showError, toast } from "../ui.js";

let geojsonPromise;
const TECHS = ["solar", "wind", "hydro"];

// Decorative heights only (no data on this screen): a stable pseudo-random value per county.
const pseudo = (code) => { const x = Math.sin(Number(code) * 12.9898) * 43758.5453; return x - Math.floor(x); };

async function shell(main, { title, lede, form, alt }) {
  main.innerHTML = `<section class="auth-screen">
    <div class="auth-stage" id="stage" aria-hidden="true"></div>
    <div class="panel auth-card">
      ${flagBand()}
      <h1>${title}</h1><p class="lede">${lede}</p>
      <form id="f" novalidate>${form}<div id="err" role="alert"></div></form>
      <p class="alt">${alt}</p>
    </div>
    <div class="auth-ribbon"><span style="--c:#f2a619">${icon("sun", 16)}Solar</span><span style="--c:#12a38a">${icon("wind", 16)}Eòlica</span><span style="--c:#2d7dd2">${icon("drop", 16)}Minihidràulica</span></div>
  </section>`;
  geojsonPromise ??= fetch("/data/comarques.geojson").then((r) => r.json());
  const geojson = await geojsonPromise;
  const values = {};
  const glyphs = {};
  geojson.features.forEach((f) => {
    const code = f.properties.code;
    values[code] = 0.15 + pseudo(code) * 0.8;
    glyphs[code] = TECHS[Math.floor(pseudo(code + 7) * 3)];
  });
  const shift = window.innerWidth > 760 ? Math.min(520, window.innerWidth * 0.34) : 0;
  let scene = null;
  if (webglAvailable()) {
    try { scene = await createTerrainScene($("#stage"), geojson, { interactive: false, ambient: true, theme: theme(), pixelRatio: 1.3 }); } catch (error) { console.warn("3D map unavailable", error); }
  }
  if (scene) {
    scene.setValues(values, { tech: "all", glyphs, animate: false });
    scene.setInsets(shift, 0);
    scene.fit(false, 0.9, 1.1);
    const stop = onTheme((name) => scene.setTheme(name));
    main.cleanup = () => { stop(); scene.destroy(); };
    return scene;
  }
  scene = createScene($("#stage"), geojson, { interactive: false, ambient: true });
  scene.setValues(values, { tech: "all", glyphs });
  scene.setTimeOfDay("noon");
  scene.fit(false, shift, 1.25);
  main.cleanup = () => scene.destroy();
  return scene;
}

function submit(form, action) {
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const button = form.querySelector("button.primary");
    const data = Object.fromEntries(new FormData(form));
    $("#err").innerHTML = "";
    button.classList.add("is-loading");
    try { await action(data); } catch (error) {
      const fields = error.details?.map((d) => `${d.field}: ${caDetail(d.message)}`).join("; ");
      showError(fields ? { message: fields } : error, $("#err"));
      form.classList.remove("shake"); void form.offsetWidth; form.classList.add("shake");
    } finally { button.classList.remove("is-loading"); }
  });
}

export async function login(main) {
  await shell(main, {
    title: "On convé construir ara a Catalunya?",
    lede: "Sol, vent i rius de les 43 comarques, comparats amb el que ja hi ha construït.",
    form: `<label>Correu electrònic<input name="email" type="email" required autocomplete="username"></label>
      <label>Contrasenya<input name="password" type="password" required autocomplete="current-password"></label>
      <button class="primary">Entra${icon("arrow", 16)}</button>`,
    alt: 'Encara no tens compte? <a href="#/register">Crea\'n un</a>',
  });
  submit($("#f"), async (form) => {
    session.set(await api.post("/auth/login", form, { auth: false }));
    location.hash = "#/map";
  });
}

export async function register(main) {
  await shell(main, {
    title: "Crea el teu compte",
    lede: "Explora l'atles d'oportunitats i segueix les comarques que t'interessen.",
    form: `<label>Nom complet<input name="full_name" maxlength="120" autocomplete="name"></label>
      <label>Correu electrònic<input name="email" type="email" required autocomplete="username"></label>
      <label>Contrasenya (8 caràcters o més, amb lletres i números)<input name="password" type="password" minlength="8" required autocomplete="new-password"></label>
      <button class="primary">Crea el compte${icon("arrow", 16)}</button>`,
    alt: 'Ja tens compte? <a href="#/login">Entra</a>',
  });
  submit($("#f"), async (form) => {
    await api.post("/auth/register", form, { auth: false });
    session.set(await api.post("/auth/login", { email: form.email, password: form.password }, { auth: false }));
    toast("Et donem la benvinguda a WattPerWeather");
    location.hash = "#/map";
  });
}
