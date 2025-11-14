"""
This module provides functions for searching and ranking documents based on a query.
"""

import numpy as np
from .utils.gemini import gemini_client
from .utils.types import LoadedSource, SearchResult


def cosine_similarity(vec1: list[float], vec2: list[float]) -> float:
    """
    Calculate the cosine similarity between two vectors.

    Args:
        vec1: The first vector.
        vec2: The second vector.

    Returns:
        The cosine similarity between the two vectors.
    """
    arr1 = np.array(vec1)
    arr2 = np.array(vec2)

    dot_product = np.dot(arr1, arr2)
    norm1 = np.linalg.norm(arr1)
    norm2 = np.linalg.norm(arr2)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    return float(dot_product / (norm1 * norm2))


def embed_query(query: str) -> list[float]:
    """
    Embed the query using the Gemini model.

    Args:
        query: The query to embed.

    Returns:
        The embedding of the query.
    """
    response = gemini_client.embed_content(
        model="models/embedding-001",
        content=query,
        task_type="RETRIEVAL_QUERY",
    )
    return response["embedding"]


def search_sources(
    query: str, sources: list[LoadedSource], top_k: int | None = None
) -> list[SearchResult]:
    """
    Search for the query in the given sources.

    Args:
        query: The query to search for.
        sources: The sources to search in.
        top_k: The number of top results to return.

    Returns:
        A list of search results.
    """
    sources_with_embeddings = [s for s in sources if s["embedding"] is not None]

    if not sources_with_embeddings:
        print("⚠️ No sources with embeddings found. Run embedding generation first.")
        return []

    print(f"🔍 Searching for: {query}")
    query_embedding = embed_query(query)

    results: list[SearchResult] = []
    for source in sources_with_embeddings:
        if source["embedding"] is None:
            continue
        similarity = cosine_similarity(query_embedding, source["embedding"])
        result: SearchResult = {
            "slug": source["slug"],
            "name": source["name"],
            "speciality": source["speciality"],
            "pdf_url": source["pdf_url"],
            "pdf_path": source["pdf_path"],
            "summary": source["summary"],
            "similarity": similarity,
        }
        results.append(result)

    results.sort(key=lambda x: x["similarity"], reverse=True)

    if top_k is not None:
        return results[:top_k]
    return results
