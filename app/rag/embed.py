# app/rag/embed.py
from rag.embedder import Embedder

_embedder_instance = Embedder()


def embed_text(text: str) -> list[float]:
    """
    Generate dense vector embedding for a clinical guideline text passage.
    """
    return _embedder_instance.embed_one(text)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Generate dense vector embeddings for a list of clinical guideline text passages.
    """
    return _embedder_instance.embed(texts)
