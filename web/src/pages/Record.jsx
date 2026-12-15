import { useEffect, useState } from "react";
import { getReadingPrompt, submitRecording } from "../api.js";
import { formatTime, useRecorder } from "../useRecorder.js";
import { TabButton } from "./Contribute.jsx";

const MODES = {
  sentence: { label: "Read a sentence", max: 30, help: "Read the sentence below out loud, the way you'd normally say it." },
  words: { label: "Say words", max: 120, help: "Say Harari words or short phrases: names of foods, family, places, greetings…" },
  story: { label: "Tell a story", max: 300, help: "Tell a short story, proverb, memory or anything about life in Harar, up to 5 minutes." },
};

// Consent is remembered in this browser so returning speakers don't re-tick it.
const store = {
  get: (k) => { try { return localStorage.getItem(k); } catch { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* storage unavailable */ } },
};

export default function Record() {
  const [mode, setMode] = useState("sentence");
  const [consent, setConsent] = useState(store.get("recConsent") === "1");
  const [consentOpen, setConsentOpen] = useState(store.get("recConsentOpen") === "1");
  const [prompt, setPrompt] = useState(null);
  const [promptError, setPromptError] = useState("");
  const [take, setTake] = useState(null); // { blob, url, seconds }
  const [fields, setFields] = useState({ transcript_har: "", translation: "" });
  const [speaker, setSpeaker] = useState({ speaker_name: "", speaker_age: "", speaker_gender: "", speaker_region: "" });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState({ text: "", ok: true });
  const [count, setCount] = useState(0);

  const rec = useRecorder({
    maxSeconds: MODES[mode].max,
    onStop: (blob, seconds) => setTake({ blob, seconds, url: URL.createObjectURL(blob) }),
  });

  useEffect(() => {
    if (mode === "sentence" && !prompt) nextPrompt();
  }, [mode]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => () => take && URL.revokeObjectURL(take.url), [take]);

  async function nextPrompt() {
    setPromptError("");
    try {
      setPrompt(await getReadingPrompt());
    } catch (ex) {
      setPrompt(null);
      setPromptError(ex.message);
    }
  }

  function switchMode(m) {
    if (rec.recording) rec.stop();
    setMode(m);
    setTake(null);
    setMsg({ text: "", ok: true });
  }

  function agree(v) {
    setConsent(v);
    store.set("recConsent", v ? "1" : "0");
  }
  function agreeOpen(v) {
    setConsentOpen(v);
    store.set("recConsentOpen", v ? "1" : "0");
  }

  async function submit() {
    if (!take) return;
    setBusy(true);
    setMsg({ text: "", ok: true });
    try {
      await submitRecording(take.blob, {
        kind: mode,
        consent: true,
        consent_open: consentOpen,
        prompt_pair_id: mode === "sentence" ? prompt?.id : null,
        ...(mode === "sentence" ? {} : fields),
        ...speaker,
      });
      setCount((c) => c + 1);
      setMsg({ text: "Thank you! Your recording was saved for review.", ok: true });
      setTake(null);
      setFields({ transcript_har: "", translation: "" });
      if (mode === "sentence") nextPrompt();
    } catch (ex) {
      setMsg({ text: ex.message, ok: false });
    } finally {
      setBusy(false);
    }
  }

  const max = MODES[mode].max;

  return (
    <section className="page">
      <div className="hero">
        <h1>Record Gey Sinan</h1>
        <p>
          If you speak Harari, record your voice. Each recording helps the translator learn real speech, and
          together they can teach a computer to understand spoken Harari one day.
        </p>
      </div>

      <div className="card consent">
        <label className="check">
          <input type="checkbox" checked={consent} onChange={(e) => agree(e.target.checked)} />
          <span>
            <strong>I agree</strong> that my recordings and the details I give can be stored and used to build Harari
            language tools. I can ask for them to be deleted at any time.
          </span>
        </label>
        <label className="check">
          <input type="checkbox" checked={consentOpen} onChange={(e) => agreeOpen(e.target.checked)} />
          <span>
            <em>Optional:</em> my recordings may also be shared in an open dataset for other researchers (without my name).
          </span>
        </label>
      </div>

      <div className="tabs" role="tablist">
        {Object.entries(MODES).map(([key, m]) => (
          <TabButton key={key} active={mode === key} onClick={() => switchMode(key)}>{m.label}</TabButton>
        ))}
      </div>

      <div className="card recorder-card">
        <p className="hint">{MODES[mode].help}</p>

        {mode === "sentence" && (
          <div className="prompt">
            {prompt ? (
              <>
                <p className="prompt-har" lang="har">{prompt.har_text}</p>
                <p className="prompt-latin">{prompt.har_latin}</p>
                <p className="prompt-tr">{prompt.other_text}</p>
                <button type="button" className="link-btn" onClick={() => { setTake(null); nextPrompt(); }}>
                  Show another sentence
                </button>
              </>
            ) : (
              <p className="hint">{promptError || "Loading a sentence…"}</p>
            )}
          </div>
        )}

        <div className="recorder">
          <button
            type="button"
            className={`record-btn${rec.recording ? " on" : ""}`}
            onClick={rec.recording ? rec.stop : rec.start}
            disabled={!consent || !rec.supported || busy || (mode === "sentence" && !prompt)}
            aria-label={rec.recording ? "Stop recording" : "Start recording"}
          >
            <span className="record-dot" />
          </button>
          <div className="recorder-info">
            <strong>{rec.recording ? "Recording…" : take ? "Recorded" : "Tap to record"}</strong>
            <span className="hint">
              {formatTime(rec.recording ? rec.seconds : take?.seconds ?? 0)} / {formatTime(max)}
            </span>
            <div className="meter" aria-hidden="true">
              <span style={{ transform: `scaleX(${rec.recording ? Math.max(0.03, rec.level) : 0})` }} />
            </div>
          </div>
        </div>
        {!consent && <p className="hint">Tick “I agree” above to start recording.</p>}
        {!rec.supported && <p className="error">This browser can't record audio. Try Chrome, Edge or Safari.</p>}
        {rec.error && <p className="error">{rec.error}</p>}

        {take && !rec.recording && (
          <div className="take">
            <audio controls src={take.url} />
            <button type="button" className="link-btn" onClick={() => setTake(null)}>Record again</button>
          </div>
        )}

        {take && !rec.recording && mode !== "sentence" && (
          <div className="row">
            <label className="field">
              <span>What did you say? <em>(Harari, Ge'ez or English letters, optional)</em></span>
              <textarea rows={3} lang="har" value={fields.transcript_har}
                onChange={(e) => setFields({ ...fields, transcript_har: e.target.value })} />
            </label>
            <label className="field">
              <span>What does it mean in English? <em>(optional)</em></span>
              <textarea rows={3} value={fields.translation}
                onChange={(e) => setFields({ ...fields, translation: e.target.value })} />
            </label>
          </div>
        )}

        {take && !rec.recording && (
          <details className="about-you">
            <summary>About you <em>(optional, helps with different ages and accents)</em></summary>
            <div className="row">
              <label className="field">
                <span>Name</span>
                <input value={speaker.speaker_name} onChange={(e) => setSpeaker({ ...speaker, speaker_name: e.target.value })} />
              </label>
              <label className="field narrow">
                <span>Age</span>
                <select value={speaker.speaker_age} onChange={(e) => setSpeaker({ ...speaker, speaker_age: e.target.value })}>
                  <option value="">—</option>
                  <option>under 18</option><option>18–29</option><option>30–49</option><option>50–69</option><option>70+</option>
                </select>
              </label>
              <label className="field narrow">
                <span>Gender</span>
                <select value={speaker.speaker_gender} onChange={(e) => setSpeaker({ ...speaker, speaker_gender: e.target.value })}>
                  <option value="">—</option><option>female</option><option>male</option><option>prefer not to say</option>
                </select>
              </label>
              <label className="field">
                <span>Where you grew up</span>
                <input placeholder="e.g. Harar (Jugol), Addis Ababa, Toronto"
                  value={speaker.speaker_region} onChange={(e) => setSpeaker({ ...speaker, speaker_region: e.target.value })} />
              </label>
            </div>
          </details>
        )}

        <div className="actions">
          <p className={`hint ${msg.ok ? "success" : "error"}`} aria-live="polite">
            {msg.text}{count > 0 && msg.ok && ` (${count} this session)`}
          </p>
          <button type="button" className="btn primary" onClick={submit} disabled={!take || busy || rec.recording}>
            {busy ? "Saving…" : "Submit recording"}
          </button>
        </div>
      </div>
    </section>
  );
}
