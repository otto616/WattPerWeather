// Thin client of the WattPerWeather REST API (same origin, proxied by nginx at /api).
const BASE = "/api";
const KEY = "wpw.session";

export class ApiError extends Error {
  constructor(status, body) {
    super(body?.error?.message || `HTTP ${status}`);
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
