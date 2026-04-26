"""
vector_store.py — FAISS Vector Store Manager

This module handles:
1. Creating/loading a FAISS index
2. Adding document embeddings to the index  
3. Searching for similar documents by query embedding

LEARNING NOTES:
- FAISS (Facebook AI Similarity Search) stores vectors and finds nearest neighbors fast
- We use L2 (Euclidean distance) index — smaller distance = more similar
- Metadata (text, source file, page number) is stored separately in a JSON file
"""

import json
import os

import faiss
import numpy as np

from app.config import CHROMA_DB_DIR

INDEX_PATH = os.path.join(CHROMA_DB_DIR, "index.faiss")
METADATA_PATH = os.path.join(CHROMA_DB_DIR, "metadata.json")


def _load_metadata() -> list[dict]:
    if os.path.exists(METADATA_PATH):
        with open(METADATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def _save_metadata(metadata: list[dict]):
    with open(METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False)


def get_or_create_index(dimension: int = 384) -> faiss.IndexFlatL2:
    """Load existing FAISS index or create a new one.
    
    dimension=384 matches the all-MiniLM-L6-v2 embedding model output size.
    IndexFlatL2 = brute-force L2 distance search (simple, great for learning).
    """
    if os.path.exists(INDEX_PATH):
        return faiss.read_index(INDEX_PATH)
    return faiss.IndexFlatL2(dimension)


def add_documents(embeddings: np.ndarray, chunks: list[dict]):
    """Add document chunks and their embeddings to the FAISS index.
    
    Args:
        embeddings: numpy array of shape (n_chunks, 384)
        chunks: list of dicts with keys: text, source, page
    """
    index = get_or_create_index(dimension=embeddings.shape[1])
    index.add(embeddings.astype(np.float32))
    faiss.write_index(index, INDEX_PATH)

    # Store metadata separately (FAISS only stores vectors, not text)
    metadata = _load_metadata()
    metadata.extend(chunks)
    _save_metadata(metadata)

    return len(chunks)


def search(query_embedding: np.ndarray, top_k: int = 5) -> list[dict]:
    """Find the top_k most similar chunks to the query.
    
    Args:
        query_embedding: numpy array of shape (1, 384)
        top_k: number of results to return
        
    Returns:
        List of dicts with keys: text, source, page, score
    """
    if not os.path.exists(INDEX_PATH):
        return []

    index = faiss.read_index(INDEX_PATH)
    if index.ntotal == 0:
        return []

    # Search returns distances and indices
    distances, indices = index.search(query_embedding.astype(np.float32), top_k)

    metadata = _load_metadata()
    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx < len(metadata) and idx >= 0:
            result = metadata[idx].copy()
            result["score"] = float(dist)
            results.append(result)

    return results
