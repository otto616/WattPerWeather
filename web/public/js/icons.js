// One consistent icon set: 24px grid, 1.8 stroke, round caps. Drawn here so nothing external is loaded.
const PATHS = {
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M18.7 5.3l-1.6 1.6M6.9 17.1l-1.6 1.6"/>',
  wind: '<path d="M3 8.5h10.5a2.7 2.7 0 1 0-2.4-3.9M3 12.5h14.5a3 3 0 1 1-2.6 4.5M3 16.5h6.5a2.4 2.4 0 1 1-2.1 3.4"/>',
  drop: '<path d="M12 3.2c3.4 4 5.8 6.9 5.8 10.2a5.8 5.8 0 0 1-11.6 0C6.2 10.1 8.6 7.2 12 3.2Z"/><path d="M9.3 14.2a2.8 2.8 0 0 0 2.1 2.2"/>',
  all: '<path d="M12 2.8l8 4.4v9.6l-8 4.4-8-4.4V7.2Z"/><path d="M4 7.2l8 4.4 8-4.4M12 11.6v9.6"/>',
  sunrise: '<path d="M3 18.5h18M6.5 18.5a5.5 5.5 0 0 1 11 0M12 6.5V9M4.8 11.3l1.5 1.5M19.2 11.3l-1.5 1.5M9.5 5l2.5-2.5L14.5 5"/>',
  sunset: '<path d="M3 18.5h18M6.5 18.5a5.5 5.5 0 0 1 11 0M12 3v3.5M4.8 11.3l1.5 1.5M19.2 11.3l-1.5 1.5M9.5 4.5L12 7l2.5-2.5"/>',
  moon: '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  fit: '<path d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  sliders: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
  chevron: '<path d="M9 6l6 6-6 6"/>',
  arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 7.8v.1"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  alert: '<path d="M12 3.5l9.5 16.5h-19Z"/><path d="M12 10v4.5M12 17.2v.1"/>',
  user: '<circle cx="12" cy="8.5" r="3.8"/><path d="M4.5 20a7.5 7.5 0 0 1 15 0"/>',
  logout: '<path d="M10 4H6.5A1.5 1.5 0 0 0 5 5.5v13A1.5 1.5 0 0 0 6.5 20H10M15 8l4 4-4 4M19 12H9.5"/>',
  star: '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9L3.5 9.7l5.9-.8Z"/>',
  refresh: '<path d="M20 11a8 8 0 0 0-14.5-4M4 4v4h4M4 13a8 8 0 0 0 14.5 4M20 20v-4h-4"/>',
  play: '<path d="M7 4.5l12 7.5-12 7.5Z"/>',
  trash: '<path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l.8 12.5h9.4L17.5 7M10 11v5M14 11v5"/>',
  edit: '<path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16Z"/>',
  layers: '<path d="M12 3.5l9 5-9 5-9-5Z"/><path d="M3 13l9 5 9-5"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.2-4.2"/>',
  up: '<path d="M12 19V5M6 11l6-6 6 6"/>',
  map: '<path d="M9 4.5L3.5 6.5v13L9 17.5l6 2 5.5-2v-13l-5.5 2Z"/><path d="M9 4.5v13M15 6.5v13"/>',
};

export function icon(name, size = 18) {
  return `<svg class="ico" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${PATHS[name] || ""}</svg>`;
}
