from functools import lru_cache

from ..config import settings


@lru_cache
def _model():
    # Imported lazily: sentence-transformers is heavy and only needed when embedding.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.embedding_model)


def embed(texts: list[str]) -> list[list[float]]:
    return _model().encode(texts, normalize_embeddings=True).tolist()


def embed_pair(pair) -> None:
    """Fill both embedding columns on a SentencePair in place.

    When embeddings are off (online), the columns stay empty; running
    scripts/setup_database.py on a computer with the model fills them in later.
    """
    if not settings.embeddings_enabled:
        return
    har, other = embed([pair.har_text, pair.other_text])
    pair.har_embedding = har
    pair.other_embedding = other
