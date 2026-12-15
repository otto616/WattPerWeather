// Log in and register: the ambient diorama behind a single card.
import { api, session } from "../api.js";
import { createScene } from "../scene.js";
import { $, showError, toast } from "../ui.js";

let geojsonPromise;
const TECHS = ["solar", "wind", "hydro"];

// Decorative heights only (no data on this screen): a stable pseudo-random value per county.
const pseudo = (code) => { const x = Math.sin(Number(code) * 12.9898) * 43758.5453; return x - Math.floor(x); };

async function shell(main, { title, lede, form, alt }) {
  main.innerHTML = `<section class="auth-screen">
    <div class="auth-stage" id="stage" aria-hidden="true"></div>
    <div class="panel auth-card">
      <h1>${title}</h1><p class="lede">${lede}</p>
      <form id="f">${form}<div id="err" role="alert"></div></form>
      <p class="alt">${alt}</p>
    </div>
    <div class="auth-ribbon"><span style="--c:#f2a619"><i></i>Solar</span><span style="--c:#12a38a"><i></i>Wind</span><span style="--c:#2d7dd2"><i></i>Small hydro</span></div>
  </section>`;
  geojsonPromise ??= fetch("/data/comarques.geojson").then((r) => r.json());
  const geojson = await geojsonPromise;
  const scene = createScene($("#stage"), geojson, { interactive: false, ambient: true });
  const values = {};
  const glyphs = {};
  geojson.features.forEach((f) => {
    const code = f.properties.code;
    values[code] = 0.15 + pseudo(code) * 0.8;
    glyphs[code] = TECHS[Math.floor(pseudo(code + 7) * 3)];
  });
  scene.setValues(values, { tech: "all", glyphs });
  const shift = window.innerWidth > 760 ? Math.min(520, window.innerWidth * 0.34) : 0;
  scene.fit(false, shift);
  main.cleanup = () => scene.destroy();
  return scene;
}

export async function login(main) {
  await shell(main, {
    title: "Where should Catalonia build next?",
    lede: "Sun, wind and river data for all 43 counties, set against what is already built.",
    form: `<label>E-mail<input name="email" type="email" required autocomplete="username"></label>
      <label>Password<input name="password" type="password" required autocomplete="current-password"></label>
      <button class="primary">Log in</button>`,
    alt: 'New here? <a href="#/register">Create an account</a>',
  });
  $("#f").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.target));
    try {
      session.set(await api.post("/auth/login", form, { auth: false }));
      location.hash = "#/map";
    } catch (error) { showError(error, $("#err")); }
  });
}

export async function register(main) {
  await shell(main, {
    title: "Create your account",
    lede: "Explore the opportunity atlas and follow the counties you care about.",
    form: `<label>Full name<input name="full_name" maxlength="120" autocomplete="name"></label>
      <label>E-mail<input name="email" type="email" required autocomplete="username"></label>
      <label>Password, 8+ characters with letters and digits<input name="password" type="password" minlength="8" required autocomplete="new-password"></label>
      <button class="primary">Create account</button>`,
    alt: 'Already registered? <a href="#/login">Log in</a>',
  });
  $("#f").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.target));
    try {
      await api.post("/auth/register", form, { auth: false });
      session.set(await api.post("/auth/login", { email: form.email, password: form.password }, { auth: false }));
      toast("Welcome to WattPerWeather");
      location.hash = "#/map";
    } catch (error) {
      const fields = error.details?.map((d) => `${d.field}: ${d.message}`).join("; ");
      showError(fields ? { message: fields } : error, $("#err"));
    }
  });
}
