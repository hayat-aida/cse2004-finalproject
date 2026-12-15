"""SQLAlchemy models. These mirror db/schema.sql (the SQL file is the source of truth)."""
import enum
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, LargeBinary, SmallInteger, String, Text, func
from sqlalchemy.dialects.postgresql import ENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

EMBED_DIM = 768


class Status(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


status_enum = ENUM(
    Status,
    name="review_status",
    create_type=False,
    values_callable=lambda e: [m.value for m in e],
)


class Contributor(Base):
    __tablename__ = "contributors"

    id: Mapped[int] = mapped_column(primary_key=True)
    display_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(255), unique=True)
    is_reviewer: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LexiconEntry(Base):
    __tablename__ = "lexicon_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    headword: Mapped[str] = mapped_column(Text)
    headword_latin: Mapped[str | None] = mapped_column(Text)
    part_of_speech: Mapped[str | None] = mapped_column(String(32))
    notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[Status] = mapped_column(status_enum, default=Status.pending)
    contributor_id: Mapped[int | None] = mapped_column(ForeignKey("contributors.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    glosses: Mapped[list["Gloss"]] = relationship(
        back_populates="entry", cascade="all, delete-orphan", lazy="selectin"
    )


class Gloss(Base):
    __tablename__ = "glosses"

    id: Mapped[int] = mapped_column(primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("lexicon_entries.id", ondelete="CASCADE"))
    lang: Mapped[str] = mapped_column(String(8))
    text: Mapped[str] = mapped_column(Text)
    example_har: Mapped[str | None] = mapped_column(Text)
    example_translation: Mapped[str | None] = mapped_column(Text)

    entry: Mapped[LexiconEntry] = relationship(back_populates="glosses")


class SentencePair(Base):
    __tablename__ = "sentence_pairs"

    id: Mapped[int] = mapped_column(primary_key=True)
    har_text: Mapped[str] = mapped_column(Text)
    other_lang: Mapped[str] = mapped_column(String(8))
    other_text: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(64), default="crowd")
    status: Mapped[Status] = mapped_column(status_enum, default=Status.pending)
    contributor_id: Mapped[int | None] = mapped_column(ForeignKey("contributors.id"))
    har_embedding = mapped_column(Vector(EMBED_DIM), nullable=True)
    other_embedding = mapped_column(Vector(EMBED_DIM), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TranslationLog(Base):
    __tablename__ = "translation_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    src_lang: Mapped[str] = mapped_column(String(8))
    tgt_lang: Mapped[str] = mapped_column(String(8))
    input_text: Mapped[str] = mapped_column(Text)
    output_text: Mapped[str] = mapped_column(Text)
    engine: Mapped[str] = mapped_column(String(32))
    confidence: Mapped[str | None] = mapped_column(String(8))
    rating: Mapped[int | None] = mapped_column(SmallInteger)
    correction: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Recording(Base):
    """A voice clip of someone speaking Harari, for building the dataset (and, later, speech recognition)."""

    __tablename__ = "recordings"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(16))  # "sentence" (read a prompt) | "words" | "story"
    prompt_pair_id: Mapped[int | None] = mapped_column(ForeignKey("sentence_pairs.id", ondelete="SET NULL"))
    file_name: Mapped[str] = mapped_column(String(64))
    # The WAV itself, stored in the database so it survives server restarts online.
    # deferred: only loaded when someone plays it.
    audio: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True, deferred=True)
    duration_sec: Mapped[float] = mapped_column(Float)
    transcript_har: Mapped[str | None] = mapped_column(Text)  # what was said, in Harari
    translation: Mapped[str | None] = mapped_column(Text)
    translation_lang: Mapped[str] = mapped_column(String(8), default="en")
    speaker_name: Mapped[str | None] = mapped_column(String(120))
    speaker_age: Mapped[str | None] = mapped_column(String(16))
    speaker_gender: Mapped[str | None] = mapped_column(String(16))
    speaker_region: Mapped[str | None] = mapped_column(String(120))
    consent_open: Mapped[bool] = mapped_column(Boolean, default=False)  # may be shared in an open dataset
    status: Mapped[Status] = mapped_column(status_enum, default=Status.pending)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    prompt: Mapped["SentencePair | None"] = relationship(lazy="joined")
