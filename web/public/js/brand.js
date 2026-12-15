// Brand: a senyera (nine stripes, five gold and four red) lying like a table with a wind turbine planted on it.
// The same stripes are the loader and the band on the login card.
export const GOLD = "#fcdd09";
export const RED = "#da121a";

export function logoSvg(size = 34) {
  const stripes = Array.from({ length: 9 }, (_, i) =>
    `<rect x="3" y="${(15 + i * 1.8).toFixed(2)}" width="34" height="1.9" fill="${i % 2 ? RED : GOLD}"/>`).join("");
  return `<svg class="logo" width="${size}" height="${size}" viewBox="0 0 40 40" aria-hidden="true">
    <defs><clipPath id="logo-clip"><rect x="3" y="15" width="34" height="16.2" rx="2.2"/></clipPath></defs>
    <rect x="3" y="19" width="34" height="18" rx="2.6" fill="#14232c"/>
    <g clip-path="url(#logo-clip)">${stripes}</g>
    <path d="M29.2 16 29.7 4.5h.6L30.8 16Z" fill="#fafbfa" stroke="#14232c" stroke-width=".7"/>
    <g transform="translate(30 4.3)"><g class="logo-blades">
      <path d="M0 0 -1.1-7.2 0-9 1.1-7.2Z"/><path d="M0 0 -1.1-7.2 0-9 1.1-7.2Z" transform="rotate(120)"/><path d="M0 0 -1.1-7.2 0-9 1.1-7.2Z" transform="rotate(240)"/></g>
      <circle r="1.3" fill="#14232c"/></g>
  </svg>`;
}

/** Loader: the nine stripes breathe one after the other, like a flag in the wind. */
export function loaderHtml(text = "") {
  const bars = Array.from({ length: 9 }, (_, i) => `<i style="--i:${i}"></i>`).join("");
  return `<div class="flag-loader" role="status"><div class="flag-bars">${bars}</div>${text ? `<p>${text}</p>` : ""}</div>`;
}

/** Decorative band of nine stripes (login card, empty states). */
export const flagBand = () => `<div class="flag-band" aria-hidden="true">${Array.from({ length: 9 }, () => "<i></i>").join("")}</div>`;
