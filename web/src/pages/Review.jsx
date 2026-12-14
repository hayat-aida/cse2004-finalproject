import { useState } from "react";
import { listPending, reviewItem } from "../api.js";
import EntryCard from "../components/EntryCard.jsx";
import { TabButton } from "./Contribute.jsx";

// The token is kept for this browser tab only.
const saved = {
  get: () => { try { return sessionStorage.getItem("adminToken") || ""; } catch { return ""; } },
  set: (v) => { try { sessionStorage.setItem("adminToken", v); } catch { /* storage unavailable */ } },
};

export default function Review() {
  const [token, setToken] = useState(saved.get);
  const [tab, setTab] = useState("pairs");
  const [queue, setQueue] = useState({ pairs: [], entries: [] });
  const [loaded, setLoaded] = useState(false);
  const [status, setStatus] = useState("Enter the admin token to load submissions.");

  async function load(e) {
    e.preventDefault();
    setStatus("Loading…");
    try {
      const [pairs, entries] = await Promise.all([listPending("pairs", token), listPending("entries", token)]);
      setQueue({ pairs, entries });
      setLoaded(true);
      setStatus("");
      saved.set(token);
    } catch (ex) {
      setLoaded(false);
      setStatus(ex.message);
    }
  }

  async function decide(item, decision) {
    try {
      await reviewItem(tab, item.id, decision, token);
      setQueue((q) => ({ ...q, [tab]: q[tab].filter((x) => x.id !== item.id) }));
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
        <p>Approve submissions so they're used for translation. Reviewers only.</p>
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
      </div>

      <p className="hint center" aria-live="polite">
        {status || (loaded && items.length === 0 ? "Nothing waiting for review here." : "")}
      </p>

      <ul className="entries">
        {items.map((item) => {
          const actions = (
            <div className="review-actions">
              <button type="button" className="btn danger" onClick={() => decide(item, "rejected")}>Reject</button>
              <button type="button" className="btn primary" onClick={() => decide(item, "approved")}>Approve</button>
            </div>
          );
          if (tab === "entries") {
            return <EntryCard key={item.id} entry={item}>{actions}</EntryCard>;
          }
          return (
            <li className="entry" key={item.id}>
              <div className="entry-head">
                <span className="entry-word" lang="har">{item.har_text}</span>
                {item.har_latin !== item.har_text && <span className="entry-latin">{item.har_latin}</span>}
              </div>
              <p style={{ margin: 0 }}>
                <span className="lang-tag">{item.other_lang.toUpperCase()}</span>
                {item.other_text}
              </p>
              <p className="note">Source: {item.source}</p>
              {actions}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
