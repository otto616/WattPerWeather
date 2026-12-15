// Thin client of the WattPerWeather REST API (same origin, proxied by nginx at /api).
const BASE = "/api";
const KEY = "wpw.session";

// The API answers in English; the web shows these messages in Catalan.
const CA_MESSAGES = [
  [/Invalid e-mail or password/i, "Correu o contrasenya incorrectes."],
  [/already exists/i, "Ja hi ha un compte amb aquest correu."],
  [/Only an administrator/i, "Només un administrador pot fer això."],
  [/Refresh token|Account disabled/i, "La sessió ha caducat. Torna a entrar."],
  [/Too many|rate/i, "Massa peticions seguides. Espera uns segons i torna-ho a provar."],
  [/Ingestion service unavailable/i, "El servei de càrrega no respon ara mateix. Les dades desades continuen disponibles."],
  [/already in progress/i, "Ja hi ha una càrrega d'aquesta font en marxa."],
];
const CA_STATUS = {
  400: "Hi ha dades que no són vàlides.", 401: "Cal entrar de nou.", 403: "No tens permís per fer això.",
  404: "No s'ha trobat el que busques.", 409: "Aquesta acció entra en conflicte amb una altra de ja feta.",
  429: "Massa peticions seguides. Espera uns segons.", 500: "Error intern. Torna-ho a provar d'aquí una estona.",
  502: "El servei intern no respon bé ara mateix.", 503: "El servei no està disponible ara mateix.", 504: "El servei triga massa a respondre.",
};
const CA_DETAILS = [
  [/at least (\d+) characters/i, (m) => `ha de tenir almenys ${m[1]} caràcters`],
  [/valid email/i, () => "no és un correu electrònic vàlid"],
  [/at least one letter and one digit/i, () => "ha de tenir almenys una lletra i un número"],
  [/Field required/i, () => "és obligatori"],
  [/at most (\d+) characters/i, (m) => `pot tenir com a màxim ${m[1]} caràcters`],
];
export function caDetail(message) {
  for (const [re, fn] of CA_DETAILS) { const m = String(message).match(re); if (m) return fn(m); }
  return message;
}
function caMessage(status, body) {
  const original = body?.error?.message || "";
  const hit = CA_MESSAGES.find(([re]) => re.test(original));
  if (hit) return hit[1];
  if (status === 400 && body?.error?.details?.length) return "Revisa els camps marcats.";
  return CA_STATUS[status] || original || `Error ${status}`;
}

export class ApiError extends Error {
  constructor(status, body) {
    super(caMessage(status, body));
    this.original = body?.error?.message;
    this.status = status;
    this.code = body?.error?.code;
    this.details = body?.error?.details || [];
    this.requestId = body?.error?.request_id;
  }
}

export const session = {
  get() {
    try { return JSON.parse(localStorage.getItem(KEY)); } catch { return null; }
  },
  set(tokens) {
    localStorage.setItem(KEY, JSON.stringify({
      access: tokens.access_token, refresh: tokens.refresh_token, role: tokens.role, userId: tokens.user_id,
    }));
  },
  clear() { localStorage.removeItem(KEY); },
};

function buildUrl(path, query) {
  const url = new URL(BASE + path, window.location.origin);
  Object.entries(query || {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") url.searchParams.set(k, v);
  });
  return url;
}

let refreshing = null;

async function refreshTokens() {
  const current = session.get();
  if (!current?.refresh) throw new ApiError(401, null);
  refreshing ??= fetch(BASE + "/auth/refresh", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: current.refresh }),
  }).then(async (r) => {
    const body = await r.json().catch(() => null);
    if (!r.ok) { session.clear(); throw new ApiError(r.status, body); }
    session.set(body);
  }).finally(() => { refreshing = null; });
  return refreshing;
}

export async function request(method, path, { body, query, headers = {}, auth = true, retry = true } = {}) {
  const init = { method, headers: { ...headers } };
  if (body !== undefined) {
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }
  const current = session.get();
  if (auth && current?.access) init.headers.Authorization = `Bearer ${current.access}`;
  const response = await fetch(buildUrl(path, query), init);
  if (response.status === 401 && auth && retry && current?.refresh && path !== "/auth/refresh") {
    await refreshTokens();  // access token expired: rotate once and retry
    return request(method, path, { body, query, headers, auth, retry: false });
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}

export const api = {
  get: (path, query) => request("GET", path, { query }),
  post: (path, body, opts = {}) => request("POST", path, { body, ...opts }),
  put: (path, body) => request("PUT", path, { body }),
  del: (path) => request("DELETE", path),
};

// Reads a Server-Sent Events stream with fetch (EventSource cannot send the Bearer token).
export async function streamEvents(path, onEvent, signal) {
  const current = session.get();
  const response = await fetch(buildUrl(path), {
    headers: { Authorization: `Bearer ${current?.access}` }, signal,
  });
  if (!response.ok) throw new ApiError(response.status, await response.json().catch(() => null));
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop();
    for (const part of parts) {
      const isError = part.startsWith("event: error");
      const line = part.split("\n").find((l) => l.startsWith("data: "));
      if (line) onEvent(JSON.parse(line.slice(6)), isError);
    }
  }
}
