"""Translation pipeline: translation memory -> retrieval -> LLM."""
import json
import re
from functools import lru_cache

from sqlalchemy.orm import Session

from ..config import settings
from ..models import TranslationLog
from ..schemas import EntryOut, PairOut, TranslateResponse
from . import retrieval
from .romanize import has_geez, romanize

LANG_NAMES = {"har": "Harari (Gey Sinan)", "en": "English", "am": "Amharic"}

SYSTEM_PROMPT = """You are a careful translator for Harari (Gey Sinan, ISO 639-3: har), \
a Semitic language of Harar, Ethiopia, written in Ethiopic (Ge'ez) script.

Harari is low-resource, so your own knowledge of it is limited. The dictionary entries and \
example translations you are given come from a community-verified dataset: treat them as \
your primary evidence and prefer them over your prior knowledge. Harari is related to \
Amharic, Silt'e and Zay, but do not assume an Amharic word is Harari unless the evidence supports it.

Whenever you write Harari, write it in Ge'ez (Ethiopic) script, never in Latin letters.

When a word is not covered by the evidence, make your best attempt, and name the uncertain \
words in "notes". Set confidence to "low" if much of the sentence is unsupported.

Respond with JSON only, no prose:
{"translation": "...", "confidence": "low" | "medium" | "high", "notes": "..."}"""


class TranslatorUnavailable(RuntimeError):
    pass


def build_prompt(text: str, src: str, tgt: str, pairs, entries, romanized_input: bool = False) -> str:
    lines: list[str] = []
    if entries:
        lines.append("## Dictionary entries")
        for e in entries:
            latin = f" ({e.headword_latin})" if e.headword_latin else ""
            pos = f" <{e.part_of_speech}>" if e.part_of_speech else ""
            glosses = "; ".join(f"[{g.lang}] {g.text}" for g in e.glosses)
            lines.append(f"- {e.headword}{latin}{pos}: {glosses}")
        lines.append("")
    if pairs:
        lines.append("## Example translations")
        for p in pairs:
            lines.append(f"- Harari: {p.har_text}\n  {LANG_NAMES[p.other_lang]}: {p.other_text}")
        lines.append("")
    if romanized_input:
        lines.append(
            "Note: the Harari text below is typed in Latin letters, not Ge'ez, and the spelling may be "
            "informal. Match it against the romanized forms (in parentheses) of the dictionary entries."
        )
    lines.append(f"## Task\nTranslate from {LANG_NAMES[src]} to {LANG_NAMES[tgt]}:")
    lines.append(f"<text>\n{text}\n</text>")
    return "\n".join(lines)


def parse_llm_json(raw: str) -> dict:
    """Read the AI's JSON answer, tolerating code fences, extra text, nulls and lists."""
    cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    data = None
    candidates = [cleaned]
    if "{" in cleaned and "}" in cleaned:
        candidates.append(cleaned[cleaned.find("{") : cleaned.rfind("}") + 1])
    for c in candidates:
        try:
            data = json.loads(c)
            break
        except json.JSONDecodeError:
            continue

    if not isinstance(data, dict):
        # Not valid JSON (e.g. cut off): try to rescue just the translation.
        m = re.search(r'"translation"\s*:\s*"((?:[^"\\]|\\.)*)"', cleaned)
        if m:
            try:
                text = json.loads(f'"{m.group(1)}"')
            except json.JSONDecodeError:
                text = m.group(1)
        else:
            text = cleaned
        return {"translation": text.strip(), "confidence": "low", "notes": "The AI's answer wasn't in the expected format."}

    def as_text(v):
        if v is None:
            return ""
        if isinstance(v, list):
            return " ".join(str(x) for x in v)
        return str(v)

    confidence = as_text(data.get("confidence")).strip().lower()
    return {
        "translation": as_text(data.get("translation")).strip(),
        "confidence": confidence if confidence in ("low", "medium", "high") else "low",
        "notes": as_text(data.get("notes")).strip(),
    }


class Translator:
    def __init__(self):
        self.client = None
        if settings.anthropic_api_key:
            from anthropic import Anthropic

            self.client = Anthropic(api_key=settings.anthropic_api_key, max_retries=3, timeout=60)

    def _llm(self, prompt: str) -> dict:
        if self.client is None:
            raise TranslatorUnavailable("ANTHROPIC_API_KEY is not set")
        import anthropic

        try:
            resp = self.client.messages.create(
                model=settings.llm_model,
                max_tokens=2048,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
        except anthropic.AuthenticationError:
            raise TranslatorUnavailable("The Anthropic API key was rejected. Check ANTHROPIC_API_KEY in .env.")
        except anthropic.NotFoundError:
            raise TranslatorUnavailable(f"The AI model '{settings.llm_model}' wasn't found. Check LLM_MODEL in .env.")
        except anthropic.RateLimitError:
            raise TranslatorUnavailable("Too many requests to the AI right now. Wait a moment and try again.")
        except anthropic.APIConnectionError:
            raise TranslatorUnavailable("Couldn't reach the Anthropic API. Check your internet connection.")
        except anthropic.APIStatusError as e:
            raise TranslatorUnavailable(f"Anthropic API error {e.status_code}: {e.message}")
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        result = parse_llm_json(text)
        if not result["translation"]:
            raise TranslatorUnavailable("The AI returned an empty translation. Please try again.")
        return result

    def translate(self, db: Session, text: str, src: str, tgt: str) -> TranslateResponse:
        text = text.strip()
        other_lang = tgt if src == "har" else src
        # Harari typed in Latin letters: the stored data is Ge'ez, so skip exact matching and
        # sentence-similarity search, and rely on the dictionary's romanized forms instead.
        romanized_input = src == "har" and not has_geez(text)

        exact = None if romanized_input else retrieval.find_exact(db, text, src, other_lang)
        if exact:
            result = {
                "translation": exact.other_text if src == "har" else exact.har_text,
                "confidence": "high",
                "notes": "Exact match in the verified dataset.",
            }
            engine, pairs, entries = "memory", [exact], []
        else:
            pairs = [] if romanized_input else retrieval.similar_pairs(db, text, src, other_lang, settings.retrieval_k)
            entries = retrieval.lexicon_hits(db, text, src)
            result = self._llm(build_prompt(text, src, tgt, pairs, entries, romanized_input))
            engine = "llm"

        log = TranslationLog(
            src_lang=src,
            tgt_lang=tgt,
            input_text=text,
            output_text=result["translation"],
            engine=engine,
            confidence=result["confidence"],
        )
        db.add(log)
        db.commit()

        return TranslateResponse(
            translation=result["translation"],
            translation_latin=romanize(result["translation"]) if tgt == "har" else None,
            confidence=result["confidence"],
            notes=result["notes"],
            engine=engine,
            log_id=log.id,
            examples=[PairOut.model_validate(p) for p in pairs],
            lexicon=[EntryOut.model_validate(e) for e in entries],
        )


@lru_cache
def get_translator() -> Translator:
    return Translator()
