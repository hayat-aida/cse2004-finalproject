"""Find evidence (dictionary entries + similar sentence pairs) to ground the LLM."""
import re

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models import Gloss, LexiconEntry, SentencePair, Status
from ..config import settings
from .embeddings import embed

# \w matches Ethiopic syllables (Unicode category Lo); Ethiopic punctuation (። ፣ ፡) is excluded.
_WORD = re.compile(r"\w+")


def tokenize(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def find_exact(db: Session, text: str, src: str, other_lang: str) -> SentencePair | None:
    """Translation memory: a verified pair whose source side matches exactly."""
    col = SentencePair.har_text if src == "har" else SentencePair.other_text
    stmt = (
        select(SentencePair)
        .where(
            SentencePair.status == Status.approved,
            SentencePair.other_lang == other_lang,
            func.lower(func.trim(col)) == text.strip().lower(),
        )
        .limit(1)
    )
    return db.scalars(stmt).first()


def similar_pairs(db: Session, text: str, src: str, other_lang: str, k: int) -> list[SentencePair]:
    if not settings.embeddings_enabled:
        return similar_pairs_by_spelling(db, text, src, other_lang, k)
    vec = embed([text])[0]
    col = SentencePair.har_embedding if src == "har" else SentencePair.other_embedding
    stmt = (
        select(SentencePair)
        .where(
            SentencePair.status == Status.approved,
            SentencePair.other_lang == other_lang,
            col.is_not(None),
        )
        .order_by(col.cosine_distance(vec))
        .limit(k)
    )
    return list(db.scalars(stmt))


def similar_pairs_by_spelling(db: Session, text: str, src: str, other_lang: str, k: int) -> list[SentencePair]:
    """Lightweight fallback: rank sentences by shared letter-triples (pg_trgm)."""
    col = SentencePair.har_text if src == "har" else SentencePair.other_text
    score = func.similarity(col, text)
    stmt = (
        select(SentencePair)
        .where(SentencePair.status == Status.approved, SentencePair.other_lang == other_lang, score > 0.1)
        .order_by(score.desc())
        .limit(k)
    )
    return list(db.scalars(stmt))


def lexicon_hits(db: Session, text: str, src: str, limit: int = 30) -> list[LexiconEntry]:
    """Fuzzy-match each word of the input against the dictionary.

    Trigram similarity (%) gives partial credit for Harari words carrying prefixes/suffixes.
    TODO: replace with a real morphological analyzer / stemmer once one exists.
    """
    words = list(dict.fromkeys(tokenize(text)))[:25]
    if not words:
        return []

    if src == "har":
        conds = []
        for w in words:
            conds += [LexiconEntry.headword.op("%")(w), LexiconEntry.headword_latin.op("%")(w)]
        stmt = select(LexiconEntry).where(LexiconEntry.status == Status.approved, or_(*conds))
    else:
        conds = [Gloss.text.op("%")(w) for w in words if len(w) > 2]
        if not conds:
            return []
        stmt = (
            select(LexiconEntry)
            .join(Gloss)
            .where(LexiconEntry.status == Status.approved, Gloss.lang == src, or_(*conds))
        )
    seen, out = set(), []
    for e in db.scalars(stmt.limit(limit * 2)):
        if e.id not in seen:
            seen.add(e.id)
            out.append(e)
    return out[:limit]
