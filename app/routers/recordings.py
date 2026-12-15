"""Voice recordings: people record Harari (reading a sentence, saying words, or telling a story),
and reviewers listen, correct the transcript, and approve.

Also /transcribe: rough speech-to-text for the Translate page's Harari mic.
"""
import random
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import Recording, SentencePair, Status
from ..schemas import PairOut, RecordingOut, RecordingReview, TranscriptOut
from ..services.audio import AudioError, read_wav, transcribe
from ..services.embeddings import embed_pair
from ..services.romanize import romanize
from .contribute import require_reviewer

router = APIRouter(tags=["recordings"])

MAX_BYTES = 25 * 1024 * 1024
MAX_SECONDS = {"sentence": 30, "words": 120, "story": 300}
RECORDINGS = Path(settings.recordings_dir)


async def _read_audio(audio: UploadFile):
    data = await audio.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "That recording is too large.")
    try:
        samples, rate = read_wav(data)
    except AudioError as e:
        raise HTTPException(400, str(e))
    return data, samples, rate


def _clean(v: str | None, limit: int = 5000) -> str | None:
    v = (v or "").strip()
    return v[:limit] or None


# ---------- speech-to-text (Translate page) ----------
@router.post("/transcribe", response_model=TranscriptOut)
async def transcribe_audio(audio: UploadFile = File(...)):
    _, samples, rate = await _read_audio(audio)
    if len(samples) / rate > 30:
        raise HTTPException(400, "Keep it under 30 seconds.")
    if len(samples) / rate < 0.3:
        raise HTTPException(400, "That was too short. Hold the mic a little longer.")
    try:
        text = await run_in_threadpool(transcribe, samples, rate)
    except AudioError as e:
        raise HTTPException(503, str(e))
    except Exception as e:
        raise HTTPException(503, f"Speech-to-text failed ({type(e).__name__}). Type the text instead.")
    if not text:
        raise HTTPException(422, "Couldn't make out any words. Try speaking closer to the mic.")
    return TranscriptOut(
        text=text,
        latin=romanize(text),
        note="Harari speech is transcribed with an Amharic model, so check and fix the words.",
    )


# ---------- contributors ----------
@router.get("/recordings/prompt", response_model=PairOut)
def random_prompt(db: Session = Depends(get_db)):
    """A verified Harari sentence for someone to read aloud."""
    total = db.scalar(select(func.count()).select_from(SentencePair).where(SentencePair.status == Status.approved))
    if not total:
        raise HTTPException(404, "There are no approved sentences to read yet.")
    stmt = (
        select(SentencePair)
        .where(SentencePair.status == Status.approved)
        .offset(random.randrange(total))
        .limit(1)
    )
    return db.scalars(stmt).first()


@router.post("/recordings", response_model=RecordingOut, status_code=201)
async def create_recording(
    audio: UploadFile = File(...),
    kind: str = Form(...),
    consent: bool = Form(...),
    consent_open: bool = Form(False),
    prompt_pair_id: int | None = Form(None),
    transcript_har: str | None = Form(None),
    translation: str | None = Form(None),
    translation_lang: str = Form("en"),
    speaker_name: str | None = Form(None),
    speaker_age: str | None = Form(None),
    speaker_gender: str | None = Form(None),
    speaker_region: str | None = Form(None),
    db: Session = Depends(get_db),
):
    if kind not in MAX_SECONDS:
        raise HTTPException(400, "kind must be sentence, words or story")
    if not consent:
        raise HTTPException(400, "Please agree to the consent statement before recording.")
    if translation_lang not in ("en", "am"):
        raise HTTPException(400, "translation_lang must be en or am")

    data, samples, rate = await _read_audio(audio)
    duration = len(samples) / rate
    if duration < 0.5:
        raise HTTPException(400, "That recording is too short.")
    if duration > MAX_SECONDS[kind] + 2:
        raise HTTPException(400, f"Keep it under {MAX_SECONDS[kind] // 60 or MAX_SECONDS[kind]} "
                                 f"{'minutes' if MAX_SECONDS[kind] >= 120 else 'seconds'}.")

    prompt = db.get(SentencePair, prompt_pair_id) if prompt_pair_id else None
    if kind == "sentence" and prompt:
        # Reading a verified sentence: we already know the words and the meaning.
        transcript_har = transcript_har or prompt.har_text
        translation = translation or prompt.other_text
        translation_lang = prompt.other_lang

    file_name = f"{uuid.uuid4().hex}.wav"

    rec = Recording(
        kind=kind,
        prompt_pair_id=prompt.id if prompt else None,
        file_name=file_name,
        audio=data,
        duration_sec=round(duration, 2),
        transcript_har=_clean(transcript_har),
        translation=_clean(translation),
        translation_lang=translation_lang,
        speaker_name=_clean(speaker_name, 120),
        speaker_age=_clean(speaker_age, 16),
        speaker_gender=_clean(speaker_gender, 16),
        speaker_region=_clean(speaker_region, 120),
        consent_open=consent_open,
        status=Status.pending,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


# ---------- reviewers ----------
review = APIRouter(prefix="/review/recordings", tags=["review"], dependencies=[Depends(require_reviewer)])


@review.get("", response_model=list[RecordingOut])
def list_recordings(status: Status = Status.pending, limit: int = Query(50, le=200), db: Session = Depends(get_db)):
    stmt = select(Recording).where(Recording.status == status).order_by(Recording.id).limit(limit)
    return list(db.scalars(stmt).unique())


@review.get("/{rec_id}/audio")
def recording_audio(rec_id: int, db: Session = Depends(get_db)):
    rec = db.get(Recording, rec_id)
    if not rec:
        raise HTTPException(404, "recording not found")
    if rec.audio:
        return Response(rec.audio, media_type="audio/wav")
    path = RECORDINGS / rec.file_name  # recordings saved before audio moved into the database
    if not path.is_file():
        raise HTTPException(404, "audio file not found")
    return FileResponse(path, media_type="audio/wav")


@review.post("/{rec_id}", response_model=RecordingOut)
def review_recording(rec_id: int, body: RecordingReview, db: Session = Depends(get_db)):
    rec = db.get(Recording, rec_id)
    if not rec:
        raise HTTPException(404, "recording not found")
    if body.transcript_har is not None:
        rec.transcript_har = _clean(body.transcript_har)
    if body.translation is not None:
        rec.translation = _clean(body.translation)
    rec.status = Status(body.status)

    # Approved + transcribed + translated -> also teach the translator (unless it came from a
    # prompt sentence, which is already in the dataset).
    if (
        rec.status == Status.approved
        and body.add_to_translator
        and rec.transcript_har
        and rec.translation
        and not (rec.prompt and rec.prompt.har_text == rec.transcript_har)
    ):
        pair = SentencePair(
            har_text=rec.transcript_har,
            other_lang=rec.translation_lang,
            other_text=rec.translation,
            source="recording",
            status=Status.approved,
            reviewed_at=datetime.now(timezone.utc),
        )
        embed_pair(pair)
        db.add(pair)
    db.commit()
    db.refresh(rec)
    return rec


router.include_router(review)
