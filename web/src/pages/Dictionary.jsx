import { useEffect, useRef, useState } from "react";
import { searchDictionary } from "../api.js";
import EntryCard from "../components/EntryCard.jsx";

export default function Dictionary() {
  const [q, setQ] = useState("");
  const [lang, setLang] = useState("har");
  const [results, setResults] = useState([]);
  const [status, setStatus] = useState("");
  const inputRef = useRef(null);

  useEffect(() => inputRef.current?.focus(), []);

  // Search 300 ms after the user stops typing; ignore responses from older searches.
  useEffect(() => {
    const query = q.trim();
    if (!query) {
      setResults([]);
      setStatus("");
      return;
    }
    let cancelled = false;
    setStatus("Searching…");
    const timer = setTimeout(async () => {
      try {
        const r = await searchDictionary(query, lang);
        if (cancelled) return;
        setResults(r);
        setStatus(
          r.length
            ? `${r.length} result${r.length > 1 ? "s" : ""}`
            : `No matches for "${query}". You can add it on the Contribute page.`
        );
      } catch (ex) {
        if (cancelled) return;
        setResults([]);
        setStatus(ex.message);
      }
    }, 300);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [q, lang]);

  return (
    <section>
      <div className="hero">
        <h1>Dictionary</h1>
        <p>Search Harari words, or look up an English or Amharic meaning.</p>
      </div>

      <form className="card search-bar" role="search" onSubmit={(e) => e.preventDefault()}>
        <input
          ref={inputRef}
          type="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="e.g. ሐማል, hamal, porter"
          autoComplete="off"
          aria-label="Search"
        />
        <select value={lang} onChange={(e) => setLang(e.target.value)} aria-label="Search in">
          <option value="har">Harari words</option>
          <option value="en">English meanings</option>
          <option value="am">Amharic meanings</option>
        </select>
      </form>

      <p className="hint center" aria-live="polite">{status}</p>
      <ul className="entries">
        {results.map((e) => (
          <EntryCard key={e.id} entry={e} />
        ))}
      </ul>
    </section>
  );
}
