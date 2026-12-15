from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from .services.romanize import romanize

LangCode = Literal["har", "en", "am"]
OtherLang = Literal["en", "am"]


# ---------- Translation ----------
class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    source_lang: LangCode
    target_lang: LangCode

    @model_validator(mode="after")
    def check_pair(self):
        if self.source_lang == self.target_lang:
            raise ValueError("source_lang and target_lang must differ")
        if "har" not in (self.source_lang, self.target_lang):
            raise ValueError("one side of the translation must be Harari ('har')")
        return self


class FeedbackRequest(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    correction: str | None = Field(default=None, max_length=2000)


# ---------- Dictionary ----------
class GlossIn(BaseModel):
    lang: OtherLang
    text: str = Field(min_length=1)
    example_har: str | None = None
    example_translation: str | None = None


class GlossOut(GlossIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class EntryCreate(BaseModel):
    headword: str = Field(min_length=1)
    headword_latin: str | None = None
    part_of_speech: str | None = None
    notes: str | None = None
    glosses: list[GlossIn] = Field(min_length=1)


class EntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    headword: str
    headword_latin: str | None
    part_of_speech: str | None
    notes: str | None
    status: str
    glosses: list[GlossOut]

    @computed_field
    @property
    def headword_roman(self) -> str:
        """The book's romanization if there is one, otherwise generated from the Ge'ez."""
        return self.headword_latin or romanize(self.headword)


# ---------- Sentence pairs ----------
class PairCreate(BaseModel):
    har_text: str = Field(min_length=1, max_length=2000)
    other_lang: OtherLang
    other_text: str = Field(min_length=1, max_length=2000)
    source: str = "crowd"


class PairOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    har_text: str
    other_lang: str
    other_text: str
    source: str
    status: str

    @computed_field
    @property
    def har_latin(self) -> str:
        return romanize(self.har_text)


class ReviewAction(BaseModel):
    status: Literal["approved", "rejected"]


class TranslateResponse(BaseModel):
    translation: str  # Harari output is always Ge'ez script
    translation_latin: str | None = None  # same text in Latin letters (only when target is Harari)
    confidence: Literal["low", "medium", "high"]
    notes: str = ""
    engine: str
    log_id: int
    examples: list[PairOut] = []
    lexicon: list[EntryOut] = []


# ---------- Voice recordings ----------
class RecordingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    kind: str
    duration_sec: float
    transcript_har: str | None
    translation: str | None
    translation_lang: str
    speaker_name: str | None
    speaker_age: str | None
    speaker_gender: str | None
    speaker_region: str | None
    consent_open: bool
    status: str
    prompt: PairOut | None = None

    @computed_field
    @property
    def transcript_latin(self) -> str | None:
        return romanize(self.transcript_har) if self.transcript_har else None


class RecordingReview(BaseModel):
    status: Literal["approved", "rejected"]
    transcript_har: str | None = Field(default=None, max_length=5000)
    translation: str | None = Field(default=None, max_length=5000)
    add_to_translator: bool = True  # also save transcript + translation as a sentence pair


class TranscriptOut(BaseModel):
    text: str
    latin: str
    note: str
