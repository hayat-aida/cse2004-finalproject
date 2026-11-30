from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Gloss, LexiconEntry, Status
from ..schemas import EntryOut, LangCode

router = APIRouter(prefix="/dictionary", tags=["dictionary"])


def _escape_like(s: str) -> str:
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("/search", response_model=list[EntryOut])
def search(
    q: str = Query(min_length=1, max_length=100),
    lang: LangCode = "har",
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Fuzzy search. lang='har' searches headwords; 'en'/'am' search meanings."""
    q = q.strip().lower()
    prefix = _escape_like(q) + "%"

    if lang == "har":
        latin = func.coalesce(LexiconEntry.headword_latin, "")
        score = func.greatest(func.similarity(LexiconEntry.headword, q), func.similarity(latin, q))
        stmt = (
            select(LexiconEntry)
            .where(
                LexiconEntry.status == Status.approved,
                or_(
                    LexiconEntry.headword.op("%")(q),
                    latin.op("%")(q),
                    LexiconEntry.headword.ilike(prefix),
                    latin.ilike(prefix),
                ),
            )
            .order_by(score.desc())
        )
    else:
        stmt = (
            select(LexiconEntry)
            .join(Gloss)
            .where(
                LexiconEntry.status == Status.approved,
                Gloss.lang == lang,
                or_(Gloss.text.op("%")(q), Gloss.text.ilike("%" + _escape_like(q) + "%")),
            )
            .order_by(func.similarity(Gloss.text, q).desc())
        )

    seen, results = set(), []
    for e in db.scalars(stmt.limit(limit * 3)):
        if e.id not in seen:
            seen.add(e.id)
            results.append(e)
    return results[:limit]


@router.get("/{entry_id}", response_model=EntryOut)
def get_entry(entry_id: int, db: Session = Depends(get_db)):
    entry = db.get(LexiconEntry, entry_id)
    if not entry or entry.status != Status.approved:
        raise HTTPException(404, "entry not found")
    return entry
