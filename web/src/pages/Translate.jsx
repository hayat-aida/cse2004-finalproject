import { useState } from "react";
import { LANGS, sendFeedback, translate } from "../api.js";
import { SPEECH_LANG, useSpeech } from "../useSpeech.js";

const MAX = 2000;

// Remember the Ge'ez toggle in this browser (off by default).
const geezPref = {
  get: () => { try { return localStorage.getItem("showGeez") === "1"; } catch { return false; } },
  set: (on) => { try { localStorage.setItem("showGeez", on ? "1" : "0"); } catch { /* storage unavailable */ } },
};

export default function Translate() {
  const [showGeez, setShowGeez] = useState(geezPref.get);
  const [src, setSrc] = useState("en");
  const [tgt, setTgt] = useState("har");
  const [text, setText] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const speech = useSpeech({
    lang: SPEECH_LANG[src],
    onText: (t) => setText(t.slice(0, MAX)),
    // English/Amharic: translate as soon as you stop talking.
    // Harari: the recognizer is only approximate, so let the user check the text first.
    onDone: (t) => {
      if (src !== "har") run(t);
    },
  });

  function toggleGeez(on) {
    setShowGeez(on);
    geezPref.set(on);
  }

  // One side must be Harari, and the two sides must differ.
  function pickLang(side, value) {
    let s = side === "src" ? value : src;
    let t = side === "tgt" ? value : tgt;
    if (s === t) {
      if (side === "src") t = value === "har" ? "en" : "har";
      else s = value === "har" ? "en" : "har";
    }
    if (s !== "har" && t !== "har") {
      if (side === "src") t = "har";
      else s = "har";
    }
    setSrc(s);
    setTgt(t);
  }

  // The translation as the user currently sees it (Latin or Ge'ez for Harari).
  const shown = result && (result.lang === "har" && !showGeez ? result.translation_latin : result.translation);

  function swap() {
    setSrc(tgt);
    setTgt(src);
    if (result) setText(shown);
    setResult(null);
  }

  async function run(input) {
    const value = (input ?? text).trim();
    if (!value || loading) return;
    setLoading(true);
    setError("");
    try {
      const r = await translate({ text: value, source_lang: src, target_lang: tgt });
      setResult({ ...r, lang: tgt });
    } catch (ex) {
      setError(ex.message);
    } finally {
      setLoading(false);
    }
  }

  const placeholder =
    src !== "har"
      ? "Type, paste or tap the mic…"
      : showGeez
        ? "Type Harari in Ge'ez or in English letters…"
        : "Type Harari in English letters, e.g. hamal";

  let voiceNote = "";
  if (speech.error) voiceNote = speech.error;
  else if (speech.listening) voiceNote = src === "har" ? "Listening… (Harari uses the Amharic recognizer, so check the text before translating)" : "Listening… pause when you're done.";

  return (
    <section className="page">
      <div className="hero">
        <h1>Translate Harari</h1>
        <p>Between Gey Sinan, English and Amharic. Type, or speak with the mic.</p>
      </div>

      <form
        className="card translator"
        onSubmit={(e) => {
          e.preventDefault();
          run();
        }}
      >
        <div className="translator-bar">
          <LangSelect label="From" value={src} onChange={(v) => pickLang("src", v)} />
          <button type="button" className="icon-btn swap" onClick={swap} aria-label="Swap languages" title="Swap languages">
            <SwapIcon />
          </button>
          <LangSelect label="To" value={tgt} onChange={(v) => pickLang("tgt", v)} />
        </div>

        <div className="panes">
          <div className="pane">
            <textarea
              className="pane-input"
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) run();
              }}
              maxLength={MAX}
              lang={src}
              placeholder={placeholder}
              aria-label="Text to translate"
            />
            {voiceNote && <p className={`voice-note${speech.error ? " error" : ""}`} role="status">{voiceNote}</p>}
            <div className="pane-foot">
              {speech.supported && (
                <button
                  type="button"
                  className={`icon-btn mic${speech.listening ? " listening" : ""}`}
                  onClick={speech.listening ? speech.stop : speech.start}
                  aria-label={speech.listening ? "Stop listening" : "Speak"}
                  aria-pressed={speech.listening}
                  title={speech.listening ? "Stop listening" : "Speak"}
                >
                  <MicIcon />
                </button>
              )}
              {text && (
                <button type="button" className="link-btn" onClick={() => { setText(""); setResult(null); }}>
                  Clear
                </button>
              )}
              <span className="spacer" />
              <span className="hint">{text.length} / {MAX}</span>
            </div>
          </div>

          <div className={`pane pane-out${loading ? " loading" : ""}`} aria-live="polite">
            <div className="pane-body">
              {result ? (
                <>
                  <p className="out-text" lang={result.lang === "har" && showGeez ? "har" : result.lang}>{shown}</p>
                  {result.lang === "har" && showGeez && result.translation_latin && (
                    <p className="out-sub">{result.translation_latin}</p>
                  )}
                  {result.notes && <p className="notes">{result.notes}</p>}
                </>
              ) : (
                <p className="placeholder">{loading ? "Translating…" : "Translation"}</p>
              )}
            </div>
            {result && (
              <div className="pane-foot">
                <span className={`pill ${result.confidence}`}>{result.confidence} confidence</span>
                <span className="hint">{result.engine === "memory" ? "Verified match" : "AI translation"}</span>
                <span className="spacer" />
                <CopyButton text={shown} />
              </div>
            )}
          </div>
        </div>

        <div className="translator-foot">
          <label className="switch">
            <input type="checkbox" role="switch" checked={showGeez} onChange={(e) => toggleGeez(e.target.checked)} />
            Show Ge'ez script
          </label>
          <div className="actions">
            {error && <p className="error" role="alert">{error}</p>}
            <button type="submit" className="btn primary" disabled={loading || !text.trim()}>
              {loading ? "Translating…" : "Translate"}
            </button>
          </div>
        </div>
      </form>

      {result && <Evidence result={result} showGeez={showGeez} />}
      {/* key resets the feedback form for each new translation */}
      {result && <Feedback key={result.log_id} logId={result.log_id} />}
    </section>
  );
}

function LangSelect({ label, value, onChange }) {
  return (
    <select aria-label={label} value={value} onChange={(e) => onChange(e.target.value)}>
      {LANGS.map((l) => (
        <option key={l.code} value={l.code}>{l.name}</option>
      ))}
    </select>
  );
}

function CopyButton({ text }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      /* clipboard blocked */
    }
  }
  return (
    <button type="button" className="link-btn" onClick={copy}>{copied ? "Copied" : "Copy"}</button>
  );
}

/** A piece of Harari: Latin only, or Ge'ez with the Latin underneath. */
function Harari({ geez, latin, showGeez }) {
  if (!showGeez) return <span className="eth">{latin}</span>;
  return (
    <>
      <span className="eth" lang="har">{geez}</span>
      {latin && latin !== geez && <span className="latin">{latin}</span>}
    </>
  );
}

function Evidence({ result, showGeez }) {
  return (
    <div className="card">
      <details>
        <summary>What this translation was based on</summary>
        <div className="evidence-grid">
          <div>
            <h3>Example sentences</h3>
            <ul className="ev-list">
              {result.examples.length === 0 && <li className="ev-empty">No similar sentences in the dataset yet.</li>}
              {result.examples.map((p) => (
                <li key={p.id}>
                  <Harari geez={p.har_text} latin={p.har_latin} showGeez={showGeez} />
                  <span className="tr">{p.other_text}</span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3>Dictionary words</h3>
            <ul className="ev-list">
              {result.lexicon.length === 0 && <li className="ev-empty">No dictionary matches.</li>}
              {result.lexicon.map((e) => (
                <li key={e.id}>
                  <Harari geez={e.headword} latin={e.headword_roman} showGeez={showGeez} />
                  <span className="tr">{e.glosses.map((g) => g.text).join("; ")}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </details>
    </div>
  );
}

function Feedback({ logId }) {
  const [rating, setRating] = useState(0);
  const [correction, setCorrection] = useState("");
  const [msg, setMsg] = useState({ text: "", ok: true });
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);

  async function send() {
    const fix = correction.trim();
    if (!rating && !fix) {
      setMsg({ text: "Pick a rating or suggest a correction.", ok: false });
      return;
    }
    setBusy(true);
    try {
      await sendFeedback(logId, { rating: rating || null, correction: fix || null });
      setSent(true);
      setMsg({ text: fix ? "Thank you! Your correction was sent for review." : "Thanks for the feedback!", ok: true });
    } catch (ex) {
      setMsg({ text: ex.message, ok: false });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card feedback">
      <h2>How was this translation?</h2>
      <div className="stars" role="radiogroup" aria-label="Rating">
        {[1, 2, 3, 4, 5].map((n) => (
          <button
            key={n}
            type="button"
            role="radio"
            className={n <= rating ? "on" : ""}
            onClick={() => setRating(n)}
            aria-label={`${n} star${n > 1 ? "s" : ""}`}
            aria-checked={n === rating}
          >
            ★
          </button>
        ))}
      </div>
      <label className="field">
        <span>Know a better translation? <em>(optional; Ge'ez or English letters)</em></span>
        <textarea rows={2} maxLength={MAX} value={correction} onChange={(e) => setCorrection(e.target.value)} />
      </label>
      <div className="actions">
        <p className={`hint ${msg.ok ? "success" : "error"}`} aria-live="polite">{msg.text}</p>
        <button type="button" className="btn" onClick={send} disabled={busy || sent}>Send feedback</button>
      </div>
    </div>
  );
}

function SwapIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M7 4 3 8l4 4" /><path d="M3 8h14" /><path d="m17 20 4-4-4-4" /><path d="M21 16H7" />
    </svg>
  );
}

function MicIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0" /><path d="M12 18v3" />
    </svg>
  );
}
