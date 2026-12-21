// Command palette: Ctrl+K (or "/") opens a search over the 43 counties and the pages of the web.
import { icon } from "./icons.js";
import { esc } from "./format.js";

const flat = (text) => text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
let countiesPromise;
let dialog;
let state = { items: [], index: 0 };

function loadCounties() {
  countiesPromise ??= fetch("/data/comarques.geojson").then((r) => r.json())
    .then((g) => g.features.map((f) => ({ code: f.properties.code, name: f.properties.name })).sort((a, b) => a.name.localeCompare(b.name, "ca")))
    .catch(() => []);
  return countiesPromise;
}

function pages(isAdmin) {
  return [
    ["#/map", "Atles", "map", "Mapa de Catalunya"], ["#/overview", "Resum", "layers", "Catalunya d'un cop d'ull"],
    ["#/ranking", "Rànquing", "sliders", "Recurs i què hi ha construït"], ["#/pipeline", "En tràmit", "arrow", "Projectes en tràmit"],
    ["#/favorites", "Preferides", "star", "Les comarques que segueixes"], ["#/profile", "El meu perfil", "user", ""],
    ...(isAdmin ? [["#/admin/users", "Usuaris", "user", "Administració"], ["#/admin/etl", "Càrregues", "refresh", "Administració"],
      ["#/admin/raw", "Dades en brut", "layers", "Administració"], ["#/admin/usage", "Ús", "sliders", "Administració"]] : []),
  ].map(([href, name, ic, hint]) => ({ href, name, icon: ic, hint }));
}

function render(list) {
  const items = state.items;
  list.innerHTML = items.length ? items.map((item, i) => `<li role="option" id="pal-${i}" data-i="${i}" aria-selected="${i === state.index}">
      ${icon(item.icon, 17)}<span>${esc(item.name)}</span><small>${esc(item.hint)}</small></li>`).join("")
    : '<li class="none" role="presentation">Cap resultat. Prova amb el nom d\'una comarca o d\'una pàgina.</li>';
  list.closest("dialog").querySelector("input").setAttribute("aria-activedescendant", items.length ? `pal-${state.index}` : "");
  list.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" });
}

async function search(query, isAdmin) {
  const q = flat(query.trim());
  const counties = (await loadCounties()).map((c) => ({ href: `#/county/${c.code}`, name: c.name, icon: "map", hint: "Comarca" }));
  const all = [...pages(isAdmin), ...counties];
  state.items = (q ? all.filter((i) => flat(i.name).includes(q)).sort((a, b) => (flat(b.name).startsWith(q) - flat(a.name).startsWith(q))) : all.slice(0, 12)).slice(0, 30);
  state.index = 0;
}

export function initPalette(getSession) {
  dialog = document.createElement("dialog");
  dialog.className = "palette";
  dialog.setAttribute("aria-label", "Cerca");
  dialog.innerHTML = `<input type="search" role="combobox" aria-expanded="true" aria-controls="pal-list" placeholder="Cerca una comarca o una pàgina…" autocomplete="off" spellcheck="false">
    <ul id="pal-list" role="listbox"></ul>
    <footer><span><kbd>↑</kbd> <kbd>↓</kbd> per moure's</span><span><kbd>Intro</kbd> per obrir</span><span><kbd>Esc</kbd> per tancar</span></footer>`;
  document.body.appendChild(dialog);
  const input = dialog.querySelector("input");
  const list = dialog.querySelector("ul");
  const isAdmin = () => getSession()?.role === "admin";

  const refresh = async () => { await search(input.value, isAdmin()); render(list); };
  const go = (item) => { if (!item) return; dialog.close(); location.hash = item.href; };
  const open = async () => {
    if (!getSession() || dialog.open) return;
    input.value = "";
    dialog.showModal();          // open first so what the user types straight away is not lost
    input.focus();
    await refresh();
  };

  input.addEventListener("input", refresh);
  input.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const n = state.items.length;
      if (n) { state.index = (state.index + (event.key === "ArrowDown" ? 1 : -1) + n) % n; render(list); }
    } else if (event.key === "Enter") { event.preventDefault(); go(state.items[state.index]); }
    else if (event.key === "Escape") {          // first Esc clears the text (the browser's own behaviour), the next closes
      event.preventDefault();
      if (input.value) { input.value = ""; refresh(); } else dialog.close();
    }
  });
  list.addEventListener("click", (event) => { const li = event.target.closest("li[data-i]"); if (li) go(state.items[Number(li.dataset.i)]); });
  list.addEventListener("pointermove", (event) => {
    const li = event.target.closest("li[data-i]");
    if (li && Number(li.dataset.i) !== state.index) { state.index = Number(li.dataset.i); list.querySelectorAll("li").forEach((el, i) => el.setAttribute("aria-selected", String(i === state.index))); }
  });
  dialog.addEventListener("click", (event) => { if (event.target === dialog) dialog.close(); });
  window.addEventListener("hashchange", () => dialog.close());

  document.addEventListener("keydown", (event) => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(event.target.tagName) || event.target.isContentEditable;
    if ((event.key === "k" && (event.ctrlKey || event.metaKey)) || (event.key === "/" && !typing)) { event.preventDefault(); open(); }
  });
  document.querySelector("#open-search")?.addEventListener("click", open);
}
