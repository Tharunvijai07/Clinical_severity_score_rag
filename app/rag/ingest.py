# app/rag/ingest.py
import chromadb
from typing import Any, Optional
from rag.vector_store import VectorStore
from utils.config import CHROMA_DB_PATH, CHROMA_COLLECTION_NAME
from utils.logger import get_logger

logger = get_logger(__name__)


def ingest_guideline_chunk(
    chunk_id: str,
    text: str,
    metadata: Optional[dict[str, Any]] = None,
) -> None:
    """
    Ingest a single guideline chunk into ChromaDB vector store.
    metadata should include: source ('WHO'/'NICE'/'CDC'), guideline_name, version, publication_date.
    """
    if metadata is None:
        metadata = {}

    store = VectorStore()
    store.initialize()
    
    # Store chunk using VectorStore
    store.add_documents(
        texts=[text],
        metadatas=[metadata],
        ids=[chunk_id],
    )
    logger.info(f"Ingested guideline chunk ID={chunk_id} source={metadata.get('source', 'unknown')}")
