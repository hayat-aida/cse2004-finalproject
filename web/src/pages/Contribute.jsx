import { useState } from "react";
import { contributeEntry, contributePair } from "../api.js";

export default function Contribute() {
  const [tab, setTab] = useState("pair");

  return (
    <section className="page">
      <div className="hero">
        <h1>Teach the translator</h1>
        <p>
          Add Harari sentences you know with their meaning. Once a reviewer approves them, the translator
          uses them right away as examples, so it gets better at whole sentences, not just single words.
        </p>
      </div>

      <div className="tabs" role="tablist">
        <TabButton active={tab === "pair"} onClick={() => setTab("pair")}>Add a sentence</TabButton>
        <TabButton active={tab === "word"} onClick={() => setTab("word")}>Add a word</TabButton>
      </div>

      {tab === "pair" ? <PairForm /> : <WordForm />}
    </section>
  );
}

export function TabButton({ active, onClick, children }) {
  return (
    <button type="button" role="tab" aria-selected={active} className={`tab${active ? " active" : ""}`} onClick={onClick}>
      {children}
    </button>
  );
}

/** Shared submit logic: busy state + success/error message. */
function useSubmit() {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState({ text: "", ok: true });

  async function run(fn, onSuccess) {
    setBusy(true);
    setMsg({ text: "", ok: true });
    try {
      await fn();
      setMsg({ text: "Thank you! Submitted for review.", ok: true });
      onSuccess();
    } catch (ex) {
      setMsg({ text: ex.message, ok: false });
    } finally {
      setBusy(false);
    }
  }
  return { busy, msg, run };
}

function FormActions({ busy, msg, label }) {
  return (
    <div className="actions">
      <p className={`hint ${msg.ok ? "success" : "error"}`} aria-live="polite">{msg.text}</p>
      <button type="submit" className="btn primary" disabled={busy}>{busy ? "Submitting…" : label}</button>
    </div>
  );
}

function PairForm() {
  const empty = { har_text: "", other_lang: "en", other_text: "", source: "crowd" };
  const [form, setForm] = useState(empty);
  const { busy, msg, run } = useSubmit();
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  function submit(e) {
    e.preventDefault();
    run(
      () => contributePair({ ...form, har_text: form.har_text.trim(), other_text: form.other_text.trim() }),
      () => setForm({ ...empty, other_lang: form.other_lang, source: form.source })
    );
  }

  return (
    <form className="card" onSubmit={submit}>
      <label className="field">
        <span>Harari sentence <em>(Ge'ez script is best; English letters are OK)</em></span>
        <textarea rows={3} required maxLength={2000} lang="har" value={form.har_text} onChange={set("har_text")}
          placeholder="e.g. ሊጂ ኪታብ ይቀራል  or  liji kitab yiqaral" />
      </label>
      <div className="row">
        <label className="field narrow">
          <span>Translation language</span>
          <select value={form.other_lang} onChange={set("other_lang")}>
            <option value="en">English</option>
            <option value="am">Amharic</option>
          </select>
        </label>
        <label className="field narrow">
          <span>Where is it from?</span>
          <select value={form.source} onChange={set("source")}>
            <option value="crowd">I know it</option>
            <option value="family">Family / elders</option>
            <option value="book">A book</option>
            <option value="media">Radio / TV / online</option>
          </select>
        </label>
      </div>
      <label className="field">
        <span>What it means</span>
        <textarea rows={3} required maxLength={2000} value={form.other_text} onChange={set("other_text")}
          placeholder="e.g. The boy reads a book." />
      </label>
      <FormActions busy={busy} msg={msg} label="Submit sentence" />
    </form>
  );
}

let glossKey = 0;
const newGloss = () => ({ key: ++glossKey, lang: "en", text: "", example_har: "", example_translation: "" });

function WordForm() {
  const empty = { headword: "", headword_latin: "", part_of_speech: "", notes: "" };
  const [form, setForm] = useState(empty);
  const [glosses, setGlosses] = useState([newGloss()]);
  const { busy, msg, run } = useSubmit();
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const updateGloss = (key, field, value) =>
    setGlosses(glosses.map((g) => (g.key === key ? { ...g, [field]: value } : g)));
  const removeGloss = (key) => glosses.length > 1 && setGlosses(glosses.filter((g) => g.key !== key));

  function submit(e) {
    e.preventDefault();
    const opt = (v) => v.trim() || null;
    const body = {
      headword: form.headword.trim(),
      headword_latin: opt(form.headword_latin),
      part_of_speech: opt(form.part_of_speech),
      notes: opt(form.notes),
      glosses: glosses
        .filter((g) => g.text.trim())
        .map((g) => ({
          lang: g.lang,
          text: g.text.trim(),
          example_har: opt(g.example_har),
          example_translation: opt(g.example_translation),
        })),
    };
    run(
      () => contributeEntry(body),
      () => {
        setForm(empty);
        setGlosses([newGloss()]);
      }
    );
  }

  return (
    <form className="card" onSubmit={submit}>
      <div className="row">
        <label className="field">
          <span>Harari word <em>(Ge'ez or English letters)</em></span>
          <input required lang="har" value={form.headword} onChange={set("headword")} />
        </label>
        <label className="field">
          <span>In English letters <em>(optional)</em></span>
          <input placeholder="e.g. hamal" value={form.headword_latin} onChange={set("headword_latin")} />
        </label>
        <label className="field narrow">
          <span>Part of speech</span>
          <select value={form.part_of_speech} onChange={set("part_of_speech")}>
            <option value="">—</option>
            <option value="n">noun</option>
            <option value="v">verb</option>
            <option value="adj">adjective</option>
            <option value="adv">adverb</option>
            <option value="pron">pronoun</option>
            <option value="prep">preposition</option>
            <option value="conj">conjunction</option>
            <option value="num">number</option>
            <option value="phrase">phrase</option>
            <option value="idiom">idiom</option>
          </select>
        </label>
      </div>

      <fieldset className="glosses">
        <legend>Meanings</legend>
        {glosses.map((g) => (
          <div className="gloss-row" key={g.key}>
            <select aria-label="Meaning language" value={g.lang} onChange={(e) => updateGloss(g.key, "lang", e.target.value)}>
              <option value="en">English</option>
              <option value="am">Amharic</option>
            </select>
            <input required placeholder="Meaning" aria-label="Meaning" value={g.text}
              onChange={(e) => updateGloss(g.key, "text", e.target.value)} />
            <input lang="har" placeholder="Example in Harari (optional)" aria-label="Example in Harari"
              value={g.example_har} onChange={(e) => updateGloss(g.key, "example_har", e.target.value)} />
            <input placeholder="Example translated (optional)" aria-label="Example translated"
              value={g.example_translation} onChange={(e) => updateGloss(g.key, "example_translation", e.target.value)} />
            <button type="button" className="icon-btn remove" aria-label="Remove meaning" onClick={() => removeGloss(g.key)}>
              ✕
            </button>
          </div>
        ))}
        <button type="button" className="link-btn" onClick={() => setGlosses([...glosses, newGloss()])}>
          + Add another meaning
        </button>
      </fieldset>

      <label className="field">
        <span>Notes <em>(optional: usage, dialect, loanword…)</em></span>
        <input value={form.notes} onChange={set("notes")} />
      </label>
      <FormActions busy={busy} msg={msg} label="Submit word" />
    </form>
  );
}
