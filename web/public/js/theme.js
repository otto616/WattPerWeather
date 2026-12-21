// Light / dark theme: follows the system until the user chooses; the choice is remembered.
const KEY = "wpw.theme";
const listeners = new Set();
const media = window.matchMedia("(prefers-color-scheme: dark)");

function stored() { try { return localStorage.getItem(KEY); } catch { return null; } }
export const theme = () => document.documentElement.dataset.theme || "light";

export function applyTheme(name, remember = false) {
  document.documentElement.dataset.theme = name;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", name === "dark" ? "#0c141a" : "#fffefb");
  if (remember) { try { localStorage.setItem(KEY, name); } catch { /* private mode */ } }
  listeners.forEach((fn) => fn(name));
}
export const toggleTheme = () => applyTheme(theme() === "dark" ? "light" : "dark", true);
export const onTheme = (fn) => { listeners.add(fn); return () => listeners.delete(fn); };

applyTheme(stored() || (media.matches ? "dark" : "light"));
media.addEventListener("change", (event) => { if (!stored()) applyTheme(event.matches ? "dark" : "light"); });
