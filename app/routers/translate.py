from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import SentencePair, Status, TranslationLog
from ..schemas import FeedbackRequest, TranslateRequest, TranslateResponse
from ..services.translator import Translator, TranslatorUnavailable, get_translator

router = APIRouter(prefix="/translate", tags=["translate"])


@router.post("", response_model=TranslateResponse)
def translate(
    req: TranslateRequest,
    db: Session = Depends(get_db),
    translator: Translator = Depends(get_translator),
):
    try:
        return translator.translate(db, req.text, req.source_lang, req.target_lang)
    except TranslatorUnavailable as e:
        raise HTTPException(503, str(e))


@router.post("/{log_id}/feedback")
def feedback(log_id: int, body: FeedbackRequest, db: Session = Depends(get_db)):
    """Rate a translation and optionally submit a correction.

    Corrections become *pending* sentence pairs, so reviewers can approve them into the dataset.
    """
    log = db.get(TranslationLog, log_id)
    if not log:
        raise HTTPException(404, "translation not found")

    log.rating = body.rating
    pair_id = None
    if body.correction:
        log.correction = body.correction.strip()
        if log.src_lang == "har":
            har, other_lang, other = log.input_text, log.tgt_lang, log.correction
        else:
            har, other_lang, other = log.correction, log.src_lang, log.input_text
        pair = SentencePair(
            har_text=har, other_lang=other_lang, other_text=other,
            source="correction", status=Status.pending,
        )
        db.add(pair)
        db.flush()
        pair_id = pair.id
    db.commit()
    return {"ok": True, "pending_pair_id": pair_id}
