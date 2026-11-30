"""Community contributions + reviewer moderation.

Auth here is a placeholder shared admin token. Swap in real auth (e.g. Supabase JWTs)
before launch, and set contributor_id from the logged-in user.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import Gloss, LexiconEntry, SentencePair, Status
from ..schemas import EntryCreate, EntryOut, PairCreate, PairOut, ReviewAction
from ..services.embeddings import embed_pair

router = APIRouter(tags=["contribute"])


def require_reviewer(x_admin_token: str = Header(...)):
    if x_admin_token != settings.admin_token:
        raise HTTPException(401, "invalid admin token")


# ---------- Public submissions (land as 'pending') ----------
@router.post("/contribute/entries", response_model=EntryOut, status_code=201)
def contribute_entry(body: EntryCreate, db: Session = Depends(get_db)):
    entry = LexiconEntry(
        **body.model_dump(exclude={"glosses"}),
        status=Status.pending,
        glosses=[Gloss(**g.model_dump()) for g in body.glosses],
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.post("/contribute/pairs", response_model=PairOut, status_code=201)
def contribute_pair(body: PairCreate, db: Session = Depends(get_db)):
    pair = SentencePair(**body.model_dump(), status=Status.pending)
    db.add(pair)
    db.commit()
    db.refresh(pair)
    return pair


# ---------- Reviewer queue ----------
review = APIRouter(prefix="/review", tags=["review"], dependencies=[Depends(require_reviewer)])


@review.get("/pairs", response_model=list[PairOut])
def list_pairs(status: Status = Status.pending, limit: int = Query(50, le=200), db: Session = Depends(get_db)):
    stmt = select(SentencePair).where(SentencePair.status == status).order_by(SentencePair.id).limit(limit)
    return list(db.scalars(stmt))


@review.post("/pairs/{pair_id}", response_model=PairOut)
def review_pair(pair_id: int, body: ReviewAction, db: Session = Depends(get_db)):
    pair = db.get(SentencePair, pair_id)
    if not pair:
        raise HTTPException(404, "pair not found")
    pair.status = Status(body.status)
    pair.reviewed_at = datetime.now(timezone.utc)
    if pair.status == Status.approved and pair.har_embedding is None:
        embed_pair(pair)  # only approved pairs are searchable
    db.commit()
    return pair


@review.get("/entries", response_model=list[EntryOut])
def list_entries(status: Status = Status.pending, limit: int = Query(50, le=200), db: Session = Depends(get_db)):
    stmt = select(LexiconEntry).where(LexiconEntry.status == status).order_by(LexiconEntry.id).limit(limit)
    return list(db.scalars(stmt))


@review.post("/entries/{entry_id}", response_model=EntryOut)
def review_entry(entry_id: int, body: ReviewAction, db: Session = Depends(get_db)):
    entry = db.get(LexiconEntry, entry_id)
    if not entry:
        raise HTTPException(404, "entry not found")
    entry.status = Status(body.status)
    db.commit()
    return entry


router.include_router(review)
