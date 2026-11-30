"""Bulk-import trusted data as *approved* rows.

  python scripts/import_csv.py pairs   data/sample_pairs.csv
  python scripts/import_csv.py lexicon data/sample_lexicon.csv

pairs columns:   har_text, other_lang, other_text, source
lexicon columns: headword, headword_latin, part_of_speech, lang, gloss, example_har, example_translation, notes
  (headword = Ge'ez spelling; may be blank if headword_latin is given)
  (one row per gloss; rows with the same headword + headword_latin + part_of_speech are merged)
"""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import SessionLocal  # noqa: E402
from app.models import Gloss, LexiconEntry, SentencePair, Status  # noqa: E402
from app.services.embeddings import embed  # noqa: E402


def _rows(path: str) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def import_pairs(path: str, batch: int = 256) -> None:
    rows = [r for r in _rows(path) if r["har_text"] and r["other_text"]]
    with SessionLocal() as db:
        for i in range(0, len(rows), batch):
            chunk = rows[i : i + batch]
            har_vecs = embed([r["har_text"] for r in chunk])
            other_vecs = embed([r["other_text"] for r in chunk])
            for r, hv, ov in zip(chunk, har_vecs, other_vecs):
                db.add(SentencePair(
                    har_text=r["har_text"], other_lang=r["other_lang"], other_text=r["other_text"],
                    source=r.get("source") or "import", status=Status.approved,
                    har_embedding=hv, other_embedding=ov,
                ))
            db.commit()
            print(f"imported {min(i + batch, len(rows))}/{len(rows)} pairs")


def import_lexicon(path: str) -> None:
    entries: dict[tuple, LexiconEntry] = {}
    for r in _rows(path):
        # Sources like Leslau are romanized only: fall back to the Latin form until a
        # fluent speaker adds the Ge'ez spelling.
        headword = r.get("headword") or r.get("headword_latin")
        if not headword or not r["gloss"]:
            continue
        key = (headword, r.get("headword_latin"), r.get("part_of_speech"))
        if key not in entries:
            entries[key] = LexiconEntry(
                headword=headword, headword_latin=r.get("headword_latin") or None,
                part_of_speech=r.get("part_of_speech") or None,
                notes=r.get("notes") or None, status=Status.approved,
            )
        entries[key].glosses.append(Gloss(
            lang=r["lang"], text=r["gloss"],
            example_har=r.get("example_har") or None,
            example_translation=r.get("example_translation") or None,
        ))
    with SessionLocal() as db:
        db.add_all(entries.values())
        db.commit()
    print(f"imported {len(entries)} lexicon entries")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["pairs", "lexicon"])
    ap.add_argument("path")
    args = ap.parse_args()
    (import_pairs if args.kind == "pairs" else import_lexicon)(args.path)
