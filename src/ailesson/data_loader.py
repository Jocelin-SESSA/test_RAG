"""
This module provides functions for loading summaries and embeddings from the file system.
"""

import json
from .utils.paths import GET_EMBEDDINGS_DATA_PATH, GET_SUMMARIES_DATA_PATH


def load_summary(slug: str) -> str | None:
    """
    Load the summary for a given slug from the file system.

    Args:
        slug: The slug of the summary to load.

    Returns:
        The summary as a string, or None if the summary does not exist.
    """
    summary_path = GET_SUMMARIES_DATA_PATH / f"{slug}.txt"
    if not summary_path.exists():
        return None
    with open(summary_path, "r", encoding="utf-8") as file:
        return file.read()


def load_embedding(slug: str) -> list[float] | None:
    """
    Load the embedding for a given slug from the file system.

    Args:
        slug: The slug of the embedding to load.

    Returns:
        The embedding as a list of floats, or None if the embedding does not exist.
    """
    embedding_path = GET_EMBEDDINGS_DATA_PATH / f"{slug}.json"
    if not embedding_path.exists():
        return None
    with open(embedding_path, "r", encoding="utf-8") as file:
        embedding_data = json.load(file)
        return embedding_data.get("embedding")
