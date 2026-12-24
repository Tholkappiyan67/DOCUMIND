from functools import lru_cache

from app.config import EMBEDDING_MODEL


@lru_cache                      # load the model once, then reuse it
def _model():
    from sentence_transformers import SentenceTransformer   # slow import
    return SentenceTransformer(EMBEDDING_MODEL, device="cpu")


def embed(texts: list[str]) -> list[list[float]]:
    # each text becomes a list of 384 numbers that represents its meaning
    return _model().encode(texts, normalize_embeddings=True).tolist()