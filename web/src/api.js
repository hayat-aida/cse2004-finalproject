// All calls to the FastAPI backend live here.
// In development Vite forwards /api to http://localhost:8000 (see vite.config.js).
// To call a different server, set VITE_API_BASE in web/.env.local.
// On GitHub Pages this is the Render back end, e.g. https://your-app.onrender.com/api
const BASE = (import.meta.env.VITE_API_BASE || "/api").replace(/\/$/, "");

export const LANGS = [
  { code: "en", name: "English" },
  { code: "har", name: "Harari (Gey Sinan)" },
  { code: "am", name: "Amharic" },
];

// form: a FormData (for file uploads); body: a JSON object; raw: return the Response itself.
async function request(path, { method = "GET", body, form, token, raw = false, retries = 0 } = {}) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (token) headers["X-Admin-Token"] = token;

  let res;
  try {
    res = await fetch(BASE + path, { method, headers, body: form ?? (body ? JSON.stringify(body) : undefined) });
  } catch {
    if (retries > 0) return retry();
    throw new Error("Can't reach the server. Is the backend running?");
  }
  // 502/503/504 are usually a hiccup (server restarting, AI busy): try once more.
  if ([502, 503, 504].includes(res.status) && retries > 0) return retry();
  if (raw && res.ok) return res;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const d = data?.detail;
    const msg = Array.isArray(d) ? d.map((x) => x.msg.replace(/^Value error, /, "")).join("; ") : d;
    throw new Error(msg || `Request failed (${res.status}). Check the back-end terminal for details.`);
  }
  return data;

  async function retry() {
    await new Promise((r) => setTimeout(r, 1200));
    return request(path, { method, body, form, token, raw, retries: retries - 1 });
  }
}

// Which optional features the server has turned on (e.g. speech_to_text is off online).
export const getHealth = () => request("/health");

export const translate = (body) => request("/translate", { method: "POST", body, retries: 1 });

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

// ---------- voice ----------
function audioForm(blob, fields = {}) {
  const form = new FormData();
  form.append("audio", blob, "recording.wav");
  for (const [k, v] of Object.entries(fields)) {
    if (v !== null && v !== undefined && v !== "") form.append(k, String(v));
  }
  return form;
}

export const transcribe = (wavBlob) => request("/transcribe", { method: "POST", form: audioForm(wavBlob) });

export const getReadingPrompt = () => request("/recordings/prompt");

export const submitRecording = (wavBlob, fields) =>
  request("/recordings", { method: "POST", form: audioForm(wavBlob, fields) });

export const listRecordings = (token) => request("/review/recordings?status=pending", { token });

export async function recordingAudioUrl(id, token) {
  const res = await request(`/review/recordings/${id}/audio`, { token, raw: true });
  return URL.createObjectURL(await res.blob());
}

export const reviewRecording = (id, body, token) =>
  request(`/review/recordings/${id}`, { method: "POST", body, token });
