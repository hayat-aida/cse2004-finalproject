"""Audio helpers: read the WAV files the website records, and speech-to-text.

There is no speech recognizer for Harari yet. `transcribe` uses Meta's MMS model with the
Amharic adapter, which writes Ge'ez and has similar sounds, so the result is a rough draft
that the user should correct. The recordings people contribute are exactly the data needed
to train a real Harari adapter later.
"""
import io
from functools import lru_cache

import numpy as np

from ..config import settings

TARGET_RATE = 16_000


class AudioError(ValueError):
    pass


def read_wav(data: bytes) -> tuple[np.ndarray, int]:
    """Return mono float32 samples in [-1, 1] and the sample rate."""
    from scipy.io import wavfile

    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise AudioError("Audio must be a WAV file.")
    try:
        rate, samples = wavfile.read(io.BytesIO(data))
    except Exception as e:  # malformed file
        raise AudioError(f"Couldn't read the audio file ({e}).")
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    if samples.dtype == np.int16:
        samples = samples.astype(np.float32) / 32768.0
    elif samples.dtype == np.int32:
        samples = samples.astype(np.float32) / 2147483648.0
    elif samples.dtype == np.uint8:
        samples = (samples.astype(np.float32) - 128) / 128.0
    return samples.astype(np.float32), int(rate)


def to_16k(samples: np.ndarray, rate: int) -> np.ndarray:
    if rate == TARGET_RATE:
        return samples
    from math import gcd

    from scipy.signal import resample_poly

    g = gcd(rate, TARGET_RATE)
    return resample_poly(samples, TARGET_RATE // g, rate // g).astype(np.float32)


@lru_cache
def _asr():
    from transformers import AutoProcessor, Wav2Vec2ForCTC

    processor = AutoProcessor.from_pretrained(settings.asr_model, target_lang=settings.asr_lang)
    model = Wav2Vec2ForCTC.from_pretrained(
        settings.asr_model, target_lang=settings.asr_lang, ignore_mismatched_sizes=True
    )
    model.eval()
    return processor, model


def transcribe(samples: np.ndarray, rate: int) -> str:
    import torch

    if not settings.asr_enabled:
        raise AudioError("Speech-to-text is turned off (ASR_ENABLED=false in .env).")
    audio = to_16k(samples, rate)
    processor, model = _asr()
    inputs = processor(audio, sampling_rate=TARGET_RATE, return_tensors="pt")
    with torch.no_grad():
        logits = model(**inputs).logits
    ids = torch.argmax(logits, dim=-1)[0]
    return processor.decode(ids).strip()
