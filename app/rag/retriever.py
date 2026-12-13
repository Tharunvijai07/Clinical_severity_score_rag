# app/rag/retriever.py
from typing import Any
from rag.retriever import Retriever as BaseRetriever
from utils.logger import get_logger

logger = get_logger(__name__)

_retriever_instance: BaseRetriever | None = None


def _get_retriever() -> BaseRetriever:
    global _retriever_instance
    if _retriever_instance is None:
        _retriever_instance = BaseRetriever()
    return _retriever_instance


def retrieve_relevant_guidance(query: str, top_k: int = 5) -> list[dict[str, Any]]:
    """
    Retrieve relevant medical guidelines for the given query.

    Returns
    -------
    list[dict]
        List of dicts formatted as
        {"chunk_id": str, "text": str, "metadata": dict, "similarity": float, "source": str}
    """
    retriever = _get_retriever()
    chunks = retriever.retrieve(query=query, top_k=top_k)

    results = []
    for chunk in chunks:
        results.append({
            "chunk_id": chunk.chunk_id,
            "text": chunk.text,
            "metadata": {"source": chunk.source},
            "similarity": chunk.similarity,
            "source": chunk.source,
        })
    return results
