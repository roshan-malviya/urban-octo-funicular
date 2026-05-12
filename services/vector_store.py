"""
ChromaDB vector store wrapper for document indexing and RAG retrieval.

Provides:
  - Index document chunks with section metadata
  - Query by text similarity for RAG re-verification
"""

import logging
from typing import Dict, List, Optional

import chromadb
import google.generativeai as genai

import config

logger = logging.getLogger(__name__)


class VectorStore:
    """Wrapper around ChromaDB for document chunk storage and retrieval."""

    def __init__(self):
        self.client = chromadb.PersistentClient(path=str(config.CHROMA_DB_DIR))
        self._collection = None
        genai.configure(api_key=config.GOOGLE_API_KEY)

    @property
    def collection(self):
        if self._collection is None:
            self._collection = self.client.get_or_create_collection(
                name=config.CHROMA_COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def reset(self):
        """Delete and recreate the collection (fresh start)."""
        try:
            self.client.delete_collection(config.CHROMA_COLLECTION_NAME)
        except Exception:
            pass
        self._collection = None
        logger.info("Vector store reset")

    def _get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using Google's embedding model."""
        embeddings = []
        # Process in batches of 100 (API limit)
        batch_size = 100
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            result = genai.embed_content(
                model=config.EMBEDDING_MODEL,
                content=batch,
                task_type="retrieval_document",
            )
            embeddings.extend(result["embedding"])
        return embeddings

    def index_chunks(self, chunks: List[Dict]) -> int:
        """
        Index document chunks into ChromaDB.

        Args:
            chunks: List of dicts with 'text', 'section_heading',
                    'section_category', 'chunk_index'.

        Returns:
            Number of chunks indexed.
        """
        if not chunks:
            return 0

        self.reset()

        texts = [c["text"] for c in chunks if c["text"].strip()]
        if not texts:
            return 0

        ids = [f"chunk_{c['chunk_index']}" for c in chunks if c["text"].strip()]
        metadatas = [
            {
                "section_heading": c.get("section_heading", "Unknown"),
                "section_category": c.get("section_category", "Other"),
                "chunk_index": c.get("chunk_index", 0),
            }
            for c in chunks
            if c["text"].strip()
        ]

        embeddings = self._get_embeddings(texts)

        self.collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        logger.info(f"Indexed {len(texts)} chunks into vector store")
        return len(texts)

    def query(
        self,
        query_text: str,
        n_results: int = config.CHROMA_TOP_K,
        section_filter: Optional[str] = None,
    ) -> List[Dict]:
        """
        Query the vector store for relevant chunks.

        Args:
            query_text: The search query.
            n_results: Number of results to return.
            section_filter: Optional section category to filter by.

        Returns:
            List of dicts with 'text', 'section_heading', 'section_category', 'distance'.
        """
        query_embedding = self._get_embeddings([query_text])[0]

        where_filter = None
        if section_filter:
            where_filter = {"section_category": section_filter}

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        output = []
        if results["documents"] and results["documents"][0]:
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            ):
                output.append({
                    "text": doc,
                    "section_heading": meta.get("section_heading", ""),
                    "section_category": meta.get("section_category", ""),
                    "distance": dist,
                })

        return output
