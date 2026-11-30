from types import SimpleNamespace as NS

import pytest
from pydantic import ValidationError

from app.schemas import TranslateRequest
from app.services.retrieval import tokenize
from app.services.translator import build_prompt, parse_llm_json


def test_request_requires_harari_side():
    TranslateRequest(text="hello", source_lang="en", target_lang="har")
    with pytest.raises(ValidationError):
        TranslateRequest(text="hello", source_lang="en", target_lang="am")
    with pytest.raises(ValidationError):
        TranslateRequest(text="hello", source_lang="har", target_lang="har")


def test_tokenize_handles_ethiopic_script():
    # Ethiopic full stop (።) and comma (፣) should split words, not be kept as tokens.
    assert tokenize("ሀለ፣ በለ። Hello!") == ["ሀለ", "በለ", "hello"]


def test_build_prompt_includes_evidence_and_text():
    entry = NS(headword="ሀለ", headword_latin="hala", part_of_speech="n",
               glosses=[NS(lang="en", text="placeholder")])
    pair = NS(har_text="ሀለ በለ", other_lang="en", other_text="placeholder sentence")
    prompt = build_prompt("input text", "en", "har", [pair], [entry])
    assert "ሀለ (hala) <n>: [en] placeholder" in prompt
    assert "English: placeholder sentence" in prompt
    assert "from English to Harari" in prompt
    assert "<text>\ninput text\n</text>" in prompt


def test_build_prompt_flags_romanized_input():
    prompt = build_prompt("hamal", "har", "en", [], [], romanized_input=True)
    assert "Latin letters" in prompt


def test_parse_llm_json_variants():
    assert parse_llm_json('{"translation":"x","confidence":"high","notes":""}')["translation"] == "x"
    fenced = '```json\n{"translation":"y","confidence":"medium"}\n```'
    assert parse_llm_json(fenced) == {"translation": "y", "confidence": "medium", "notes": ""}
    assert parse_llm_json('Sure! {"translation":"z","confidence":"weird"}')["confidence"] == "low"
    assert parse_llm_json("not json")["confidence"] == "low"
