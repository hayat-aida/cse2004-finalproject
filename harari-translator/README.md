# Harari Translator API

A FastAPI backend that translates between Harari (Gey Sinan) and English or Amharic. Every request goes through three steps:

1. **Translation memory:** if a verified sentence pair matches the input exactly, the API returns it directly.
2. **Retrieval:** otherwise it finds similar verified sentence pairs (pgvector + LaBSE embeddings) and fuzzy dictionary matches (pg_trgm).
3. **LLM:** Claude translates the input using those examples as evidence and returns a translation, a confidence level and notes.

Users can submit translations and corrections. These start as `pending` and only reach retrieval after a reviewer approves them, so the dataset keeps improving.

## Setup

```bash
cp .env.example .env              # add your ANTHROPIC_API_KEY
docker compose up -d              # Postgres + pgvector; runs db/schema.sql on first start
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload     # interactive docs at http://localhost:8000/docs
```

Load your data. The sample CSVs only contain headers; fill them with verified Harari data.

```bash
python scripts/import_csv.py lexicon data/sample_lexicon.csv
python scripts/import_csv.py pairs   data/sample_pairs.csv
```

Run the tests with `pytest`.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/translate` | `{text, source_lang, target_lang}`. One side must be `har`. |
| POST | `/translate/{log_id}/feedback` | Rating from 1 to 5 and/or a correction. A correction becomes a pending pair. |
| GET | `/dictionary/search?q=&lang=` | Fuzzy search: `har` searches headwords, `en`/`am` search meanings. |
| GET | `/dictionary/{id}` | A single dictionary entry. |
| POST | `/contribute/entries` | Submit a dictionary word (pending). |
| POST | `/contribute/pairs` | Submit a sentence pair (pending). |
| GET/POST | `/review/pairs`, `/review/entries` | Reviewer queue. Requires the `X-Admin-Token` header. |

## Database (`db/schema.sql`)

- `lexicon_entries` and `glosses`: Harari headwords (Ge'ez script plus optional romanization) with their English and Amharic meanings.
- `sentence_pairs`: one Harari side and one English or Amharic side, with a source (Bible, textbook, crowd, correction), a review status and an embedding for each side.
- `translation_logs`: every translation served, plus ratings and corrections. This is your evaluation set later.
- `contributors`: people who submit and review data.

## Before launch

- Replace the shared admin token with real auth (for example Supabase) and set `contributor_id` from the logged-in user.
- Add rate limiting to `/translate`, since every call costs LLM tokens.
- Once you have about 10k approved pairs, fine-tune NLLB-200 on them, add it as another `engine`, and compare it with the LLM using the ratings in `translation_logs`.
- Harari words take prefixes and suffixes, so dictionary lookup currently relies on fuzzy matching. A stemmer would improve it.

## Data from Naji's grammar (2012)

The book's Ge'ez text uses the old Power Ge'ez "Ge'ez-1" font, which comes out of the PDF as gibberish. `scripts/naji/geez1.py` converts it to Unicode, and `scripts/naji/extract_pages.py` writes one converted text file per page to `data/naji_pages/`.

The page text was then extracted into three files:

| File | Contents | Import |
|---|---|---|
| `data/naji_lexicon.csv` | Harari word → English meaning, with the book's romanization, examples and page | `python scripts/import_csv.py lexicon data/naji_lexicon.csv` |
| `data/naji_pairs.csv` | Harari sentences the book translates into English | `python scripts/import_csv.py pairs data/naji_pairs.csv` |
| `data/naji_harari_sentences.csv` | Harari sentences with no English in the book | No table yet. Useful later as monolingual data. |

Rows without an English gloss (verb forms with only a grammatical label) are kept in the CSV but skipped on import. Check rows whose `notes` mention a mismatch or an unreadable glyph with a fluent speaker. A few words lost a ታ during extraction (for example "ኪ ብ" instead of ኪታብ).
