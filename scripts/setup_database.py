"""One-step setup for a new database (e.g. Neon): creates the tables and loads Naji's data.

    python scripts/setup_database.py

It uses DATABASE_URL from .env. Safe to run more than once: it skips anything
that's already there, and fills in embeddings for sentences added on the online site.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from sqlalchemy import func, select, text  # noqa: E402

import import_csv  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.models import LexiconEntry, Recording, SentencePair  # noqa: E402


def main() -> None:
    host = settings.database_url.split("@")[-1].split("/")[0]
    print(f"Database: {host}")

    # 1. Tables
    with engine.connect() as conn:
        exists = conn.execute(text("SELECT to_regclass('public.sentence_pairs')")).scalar()
    if exists:
        print("Tables already exist, skipping db/schema.sql")
    else:
        print("Creating tables from db/schema.sql ...")
        raw = engine.raw_connection()
        try:
            raw.cursor().execute((ROOT / "db" / "schema.sql").read_text(encoding="utf-8"))
            raw.commit()
        finally:
            raw.close()
    Base.metadata.create_all(engine, tables=[Recording.__table__])

    # 2. Data
    with SessionLocal() as db:
        n_lex = db.scalar(select(func.count()).select_from(LexiconEntry))
        n_pairs = db.scalar(select(func.count()).select_from(SentencePair))

    if n_lex:
        print(f"Dictionary already has {n_lex} words, skipping")
    else:
        import_csv.import_lexicon(str(ROOT / "data" / "naji_lexicon.csv"))

    if n_pairs:
        print(f"Already has {n_pairs} sentence pairs, skipping")
    else:
        print("Loading sentence pairs (computes embeddings, takes a minute) ...")
        import_csv.import_pairs(str(ROOT / "data" / "naji_pairs.csv"))

    # 3. Sentences approved on the online site have no embeddings yet (the small server
    #    doesn't run the model). Fill them in here, where the model is available.
    if settings.embeddings_enabled:
        from app.services.embeddings import embed

        with SessionLocal() as db:
            missing = list(db.scalars(select(SentencePair).where(SentencePair.har_embedding.is_(None))))
            if missing:
                print(f"Adding embeddings to {len(missing)} sentences ...")
                for i in range(0, len(missing), 128):
                    chunk = missing[i : i + 128]
                    har = embed([p.har_text for p in chunk])
                    other = embed([p.other_text for p in chunk])
                    for p, h, o in zip(chunk, har, other):
                        p.har_embedding, p.other_embedding = h, o
                    db.commit()

    with SessionLocal() as db:
        n_lex = db.scalar(select(func.count()).select_from(LexiconEntry))
        n_pairs = db.scalar(select(func.count()).select_from(SentencePair))
    print(f"\nDone. Dictionary words: {n_lex}, sentence pairs: {n_pairs}")


if __name__ == "__main__":
    main()
