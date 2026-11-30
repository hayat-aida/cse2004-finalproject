// All calls to the FastAPI backend live here.
// In development Vite forwards /api to http://localhost:8000 (see vite.config.js).
// To call a different server, set VITE_API_BASE in web/.env.local.
const BASE = import.meta.env.VITE_API_BASE ?? "/api";

export const LANGS = [
  { code: "en", name: "English" },
  { code: "har", name: "Harari (Gey Sinan)" },
  { code: "am", name: "Amharic" },
];

async function request(path, { method = "GET", body, token } = {}) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (token) headers["X-Admin-Token"] = token;

  let res;
  try {
    res = await fetch(BASE + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  } catch {
    throw new Error("Can't reach the server. Is the backend running?");
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const d = data?.detail;
    const msg = Array.isArray(d) ? d.map((x) => x.msg.replace(/^Value error, /, "")).join("; ") : d;
    throw new Error(msg || `Request failed (${res.status})`);
  }
  return data;
}

export const translate = (body) => request("/translate", { method: "POST", body });

export const sendFeedback = (logId, body) =>
  request(`/translate/${logId}/feedback`, { method: "POST", body });

export const searchDictionary = (q, lang) =>
  request(`/dictionary/search?q=${encodeURIComponent(q)}&lang=${lang}`);

export const contributePair = (body) => request("/contribute/pairs", { method: "POST", body });

export const contributeEntry = (body) => request("/contribute/entries", { method: "POST", body });

// kind: "pairs" | "entries"
export const listPending = (kind, token) => request(`/review/${kind}?status=pending`, { token });

export const reviewItem = (kind, id, status, token) =>
  request(`/review/${kind}/${id}`, { method: "POST", body: { status }, token });
