// One dictionary entry: Harari headword, romanization, part of speech and its meanings.
export default function EntryCard({ entry, children }) {
  return (
    <li className="entry">
      <div className="entry-head">
        <span className="entry-word" lang="har">{entry.headword}</span>
        {entry.headword_roman && entry.headword_roman !== entry.headword && (
          <span className="entry-latin">{entry.headword_roman}</span>
        )}
        {entry.part_of_speech && <span className="entry-pos">{entry.part_of_speech}</span>}
      </div>
      <ol>
        {entry.glosses.map((g) => (
          <li key={g.id}>
            <span className="lang-tag">{g.lang.toUpperCase()}</span>
            {g.text}
            {g.example_har && (
              <div className="ex">
                <span lang="har">{g.example_har}</span>
                {g.example_translation && ` — ${g.example_translation}`}
              </div>
            )}
          </li>
        ))}
      </ol>
      {entry.notes && <p className="note">{entry.notes}</p>}
      {children}
    </li>
  );
}
