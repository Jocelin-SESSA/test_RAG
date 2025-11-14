"""
This module provides the business logic for the Gradio user interface.
"""

import pandas as pd
from .load_data import search
from .utils.types import LoadedSource


def organize_ranked_results(
    query: str, embeddings: list[LoadedSource], top_k: int
) -> pd.DataFrame:
    """
    Rank documents based on query and return results as a DataFrame.

    Args:
        query: The search query.
        embeddings: Pre-loaded sources with embeddings.
        top_k: Number of top results to return.

    Returns:
        DataFrame with ranked results.
    """
    if not query.strip():
        return pd.DataFrame(
            columns=[
                "Rank",
                "Name",
                "Speciality",
                "Score",
                "PDF Path",
                "Summary Preview",
            ]
        )

    results = search(query, sources=embeddings, top_k=int(top_k))

    if not results:
        return pd.DataFrame(
            columns=[
                "Rank",
                "Name",
                "Speciality",
                "Score",
                "PDF Path",
                "Summary Preview",
            ]
        )

    data = []
    for i, result in enumerate(results, 1):
        summary_preview = ""
        if result["summary"]:
            summary_preview = (
                result["summary"][:200] + "..."
                if len(result["summary"]) > 200
                else result["summary"]
            )
        data.append(
            {
                "Rank": i,
                "Name": result["name"],
                "Speciality": result["speciality"],
                "Score": round(result["similarity"], 4),
                "PDF Path": result["pdf_path"],
                "Summary Preview": summary_preview,
            }
        )
    return pd.DataFrame(data)
