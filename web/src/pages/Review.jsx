import { useEffect, useState } from "react";
import { listPending, listRecordings, recordingAudioUrl, reviewItem, reviewRecording } from "../api.js";
import EntryCard from "../components/EntryCard.jsx";
import { formatTime } from "../useRecorder.js";
import { TabButton } from "./Contribute.jsx";

// The token is kept for this browser tab only.
const saved = {
  get: () => { try { return sessionStorage.getItem("adminToken") || ""; } catch { return ""; } },
  set: (v) => { try { sessionStorage.setItem("adminToken", v); } catch { /* storage unavailable */ } },
};

export default function Review() {
  const [token, setToken] = useState(saved.get);
  const [tab, setTab] = useState("pairs");
  const [queue, setQueue] = useState({ pairs: [], entries: [], recordings: [] });
  const [loaded, setLoaded] = useState(false);
  const [status, setStatus] = useState("Enter the admin token to load submissions.");

  async function load(e) {
    e?.preventDefault();
    setStatus("Loading…");
    try {
      const [pairs, entries, recordings] = await Promise.all([
        listPending("pairs", token),
        listPending("entries", token),
        listRecordings(token),
      ]);
      setQueue({ pairs, entries, recordings });
      setLoaded(true);
      setStatus("");
      saved.set(token);
    } catch (ex) {
      setLoaded(false);
      setStatus(ex.message);
    }
  }

  const remove = (kind, id) => setQueue((q) => ({ ...q, [kind]: q[kind].filter((x) => x.id !== id) }));

  async function decide(item, decision) {
    try {
      await reviewItem(tab, item.id, decision, token);
      remove(tab, item.id);
    } catch (ex) {
      setStatus(ex.message);
    }
  }

  const items = queue[tab];
  const count = (n) => (n ? ` (${n})` : "");

  return (
    <section className="page">
      <div className="hero">
        <h1>Review queue</h1>
        <p>Approve submissions so the translator can use them. Reviewers only.</p>
      </div>

      <form className="card search-bar" onSubmit={load}>
        <input type="password" placeholder="Admin token" autoComplete="current-password" aria-label="Admin token"
          required value={token} onChange={(e) => setToken(e.target.value)} />
        <button type="submit" className="btn primary">Load queue</button>
      </form>

      <div className="tabs" role="tablist">
        <TabButton active={tab === "pairs"} onClick={() => setTab("pairs")}>
          Sentences<span className="count">{count(queue.pairs.length)}</span>
        </TabButton>
        <TabButton active={tab === "entries"} onClick={() => setTab("entries")}>
          Words<span className="count">{count(queue.entries.length)}</span>
        </TabButton>
        <TabButton active={tab === "recordings"} onClick={() => setTab("recordings")}>
          Recordings<span className="count">{count(queue.recordings.length)}</span>
        </TabButton>
      </div>

      {(status || (loaded && items.length === 0)) && (
        <p className="hint center" aria-live="polite">{status || "Nothing waiting for review here."}</p>
      )}

      <ul className="entries">
        {tab === "recordings" &&
          items.map((r) => (
            <RecordingItem key={r.id} rec={r} token={token} onDone={() => remove("recordings", r.id)} onError={setStatus} />
          ))}

        {tab !== "recordings" &&
          items.map((item) => {
            const actions = (
              <div className="review-actions">
                <button type="button" className="btn danger" onClick={() => decide(item, "rejected")}>Reject</button>
                <button type="button" className="btn primary" onClick={() => decide(item, "approved")}>Approve</button>
              </div>
            );
            if (tab === "entries") return <EntryCard key={item.id} entry={item}>{actions}</EntryCard>;
            return (
              <li className="entry" key={item.id}>
                <div className="entry-head">
                  <span className="entry-word" lang="har">{item.har_text}</span>
                  {item.har_latin !== item.har_text && <span className="entry-latin">{item.har_latin}</span>}
                </div>
                <p><span className="lang-tag">{item.other_lang.toUpperCase()}</span>{item.other_text}</p>
                <p className="note">Source: {item.source}</p>
                {actions}
              </li>
            );
          })}
      </ul>
    </section>
  );
}

const KIND_LABEL = { sentence: "Read a sentence", words: "Words", story: "Story" };

function RecordingItem({ rec, token, onDone, onError }) {
  const [url, setUrl] = useState("");
  const [transcript, setTranscript] = useState(rec.transcript_har || "");
  const [translation, setTranslation] = useState(rec.translation || "");
  const [addPair, setAddPair] = useState(rec.kind !== "sentence");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let objectUrl = "";
    recordingAudioUrl(rec.id, token)
      .then((u) => setUrl((objectUrl = u)))
      .catch((ex) => onError(ex.message));
    return () => objectUrl && URL.revokeObjectURL(objectUrl);
  }, [rec.id, token]); // eslint-disable-line react-hooks/exhaustive-deps

  async function decide(status) {
    setBusy(true);
    try {
      await reviewRecording(rec.id, { status, transcript_har: transcript, translation, add_to_translator: addPair }, token);
      onDone();
    } catch (ex) {
      onError(ex.message);
      setBusy(false);
    }
  }

  const who = [rec.speaker_name, rec.speaker_age, rec.speaker_gender, rec.speaker_region].filter(Boolean).join(" · ");

  return (
    <li className="entry">
      <div className="entry-head">
        <span className="entry-pos">{KIND_LABEL[rec.kind] || rec.kind}</span>
        <span className="hint">{formatTime(rec.duration_sec)}</span>
        {rec.consent_open && <span className="hint">· OK to share openly</span>}
      </div>
      {url ? <audio controls src={url} className="review-audio" /> : <p className="hint">Loading audio…</p>}
      {rec.prompt && <p className="note">Asked to read: <span lang="har">{rec.prompt.har_text}</span> ({rec.prompt.other_text})</p>}
      <div className="row">
        <label className="field">
          <span>What was said (Harari)</span>
          <textarea rows={2} lang="har" value={transcript} onChange={(e) => setTranscript(e.target.value)} />
        </label>
        <label className="field">
          <span>Meaning ({rec.translation_lang === "am" ? "Amharic" : "English"})</span>
          <textarea rows={2} value={translation} onChange={(e) => setTranslation(e.target.value)} />
        </label>
      </div>
      <label className="check">
        <input type="checkbox" checked={addPair} onChange={(e) => setAddPair(e.target.checked)} />
        <span>When approved, also add this as a sentence the translator can learn from (needs both boxes filled)</span>
      </label>
      {who && <p className="note">Speaker: {who}</p>}
      <div className="review-actions">
        <button type="button" className="btn danger" disabled={busy} onClick={() => decide("rejected")}>Reject</button>
        <button type="button" className="btn primary" disabled={busy} onClick={() => decide("approved")}>Approve</button>
      </div>
    </li>
  );
}
