// Resum: Catalunya d'un cop d'ull (installat, millors comarques i comarques més saturades per tecnologia, recurs mitjà).
import { api } from "../api.js";
import { meter, ring, stackBar } from "../charts.js";
import { icon } from "../icons.js";
import { $, TECH_COLOUR, TECH_NAME, esc, fmt, qualityBox } from "../ui.js";

const TECHS = ["solar", "wind", "hydro"];
const ICON = { solar: "sun", wind: "wind", hydro: "drop" };
const PERIODS = { 365: "Darrers 12 mesos", 90: "Darrers 3 mesos", 30: "Darrer mes" };
const isoDate = (daysAgo) => new Date(Date.now() - daysAgo * 86400000).toISOString().slice(0, 10);

const rows = (list, key, colour) => `<ol class="rrows">${list.map((c, i) => `<li class="rrow"><span class="n">${i + 1}</span>
  <a href="#/county/${esc(c.code)}">${esc(c.name)}</a>${meter(c[key], { color: colour })}<b>${fmt(c[key], 2)}</b></li>`).join("")}</ol>`;

export async function overview(main) {
  const period = overview.period ||= "365";
  const data = await api.get("/analytics/summary", { top: 5, date_from: isoDate(Number(period)) });
  const total = TECHS.reduce((s, t) => s + data.technologies[t].installed_mw, 0);
  const best = data.best_overall[0];
  const avg = data.catalonia_average;

  main.innerHTML = `<header class="page-head"><div><h1>Catalunya, d'un cop d'ull</h1>
      <p class="lede">Quanta energia renovable hi ha ja i on té més sentit construir-ne.</p></div>
      <div class="page-tools"><label>Dades dels<select id="period">${Object.entries(PERIODS).map(([k, v]) =>
        `<option value="${k}" ${period === k ? "selected" : ""}>${v}</option>`).join("")}</select></label></div></header>

    ${best ? `<section class="spot" aria-label="La millor comarca ara">
      ${ring(best.opportunity, { size: 92, color: "#fcdd09" })}
      <div><p class="kicker">La millor per construir-hi ara</p><h2>${esc(best.name)}</h2>
        <p>Bon recurs natural i poc construït. També destaquen ${data.best_overall.slice(1).map((c) => `<a href="#/county/${esc(c.code)}" style="color:#fff">${esc(c.name)}</a>`).join(" i ")}.</p></div>
      <a class="go" href="#/county/${esc(best.code)}"><button class="primary">Obre ${esc(best.name)}${icon("arrow", 16)}</button></a></section>` : ""}

    <section class="section"><div class="section-head"><h2>Què hi ha ja construït</h2><span class="hint">Potència instal·lada a tot Catalunya</span></div>
      <div class="card"><div class="row spread" style="align-items:baseline;margin-bottom:14px"><span class="muted">Total</span>
        <b style="font-family:var(--font-display);font-size:2rem;letter-spacing:-.025em">${fmt(total, 0)} <small style="font:550 .9rem var(--font-ui);color:var(--ink-3)">MW</small></b></div>
        ${stackBar(TECHS.map((t) => ({ label: TECH_NAME[t], value: data.technologies[t].installed_mw, color: TECH_COLOUR[t] })))}</div></section>

    <section class="section"><div class="section-head"><h2>On construir i on ja n'hi ha prou</h2>
      <span class="hint">Oportunitat = recurs natural × (1 − saturació), de 0 a 1</span></div>
      <div class="grid three">${TECHS.map((t, n) => {
        const d = data.technologies[t];
        return `<article class="card tech-panel t-${t}" style="--i:${n}"><header><h2>${icon(ICON[t], 20)}${TECH_NAME[t]}</h2>
          <div class="big">${fmt(d.installed_mw, 0)}<small>MW instal·lats</small></div></header>
          <div class="body"><h3>Millors per construir-hi</h3>${rows(d.best_opportunities.map((c) => ({ ...c })), "opportunity", TECH_COLOUR[t])}
          <h3>Més saturades (ja hi ha molt)</h3>${rows(d.most_crowded, "saturation", "#8a98a0")}</div></article>`;
      }).join("")}</div></section>

    <section class="section"><div class="section-head"><h2>El recurs natural, de mitjana</h2><span class="hint">Mitjana de les 43 comarques (Open-Meteo)</span></div>
      <div class="grid kpis">
        <div class="stat t-solar" style="--i:0"><div class="label">${icon("sun", 16)}Radiació solar</div><div class="value">${fmt(avg.radiation_mj_m2_day, 1)}<small>MJ/m²/dia</small></div>
          <div class="sub">Energia del sol que arriba a cada metre quadrat</div></div>
        <div class="stat t-wind" style="--i:1"><div class="label">${icon("wind", 16)}Potència del vent</div><div class="value">${fmt(avg.wind_power_density_w_m2, 0)}<small>W/m²</small></div>
          <div class="sub">A 10 m d'alçada; creix amb el cub de la velocitat</div></div>
        <div class="stat t-hydro" style="--i:2"><div class="label">${icon("drop", 16)}Cabal dels rius</div><div class="value">${fmt(avg.river_discharge_m3s, 1)}<small>m³/s</small></div>
          <div class="sub">Riu principal de cada comarca</div></div>
        <div class="stat" style="--i:3"><div class="label">Pluja</div><div class="value">${fmt(avg.precipitation_mm_year, 0)}<small>mm/any</small></div>
          <div class="sub">Alimenta els rius i les preses</div></div></div></section>

    <section class="section"><div class="grid three next-grid">
      <a href="#/map"><b>Atles ${icon("arrow", 16)}</b><span>El mapa de Catalunya: cada bloc és una comarca i l'alçada és la nota.</span></a>
      <a href="#/ranking"><b>Rànquing ${icon("arrow", 16)}</b><span>Recurs, saturació i correlació amb el que hi ha instal·lat.</span></a>
      <a href="#/pipeline"><b>En tràmit ${icon("arrow", 16)}</b><span>Parcs i plantes encara en tràmit, i si estan ben situats.</span></a></div></section>
    <div style="margin-top:24px">${qualityBox(data.data_quality)}</div>`;

  $("#period").addEventListener("change", (event) => { overview.period = event.target.value; overview(main); });
}
