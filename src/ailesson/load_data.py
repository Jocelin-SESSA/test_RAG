"""
This module provides functions for loading data from the file system and searching for documents.
"""

import json
from .data_loader import load_embedding, load_summary
from .search import search_sources
from .utils.paths import GET_LIST_DATA_PATH, GET_PDFS_DATA_PATH
from .utils.types import LoadedSource, SearchResult, Speciality


def load_all_data() -> list[LoadedSource]:
    """
    Load all data from the JSON file.

    Returns:
        A list of all loaded sources.
    """
    with open(GET_LIST_DATA_PATH, "r", encoding="utf-8") as file:
        specialities: list[Speciality] = json.load(file)

    loaded_sources: list[LoadedSource] = []
    for speciality in specialities:
        for source in speciality["sources"]:
            slug = source["slug"]
            loaded_source: LoadedSource = {
                "slug": slug,
                "name": source["name"],
                "speciality": speciality["name"],
                "pdf_url": source["pdf_url"],
                "pdf_path": str(GET_PDFS_DATA_PATH / f"{slug}.pdf"),
                "summary": load_summary(slug),
                "embedding": load_embedding(slug),
            }
            loaded_sources.append(loaded_source)
    return loaded_sources


def search(
    query: str, sources: list[LoadedSource] | None = None, top_k: int | None = None
) -> list[SearchResult]:
    """
    Search for the query in the given sources.

    Args:
        query: The query to search for.
        sources: The sources to search in. If None, all sources are loaded.
        top_k: The number of top results to return.

    Returns:
        A list of search results.
    """
    if sources is None:
        sources = load_all_data()
    return search_sources(query, sources, top_k)


def print_search_results(results: list[SearchResult], max_results: int = 10):
    """
    Print the search results.

    Args:
        results: The search results to print.
        max_results: The maximum number of results to print.
    """
    print(f"\n📊 Top {min(len(results), max_results)} results:\n")
    for i, result in enumerate(results[:max_results], 1):
        print(f"{i}. {result['name']}")
        print(f"   Speciality: {result['speciality']}")
        print(f"   Similarity: {result['similarity']:.4f}")
        print(f"   PDF: {result['pdf_path']}")
        if result["summary"]:
            summary_preview = (
                result["summary"][:150] + "..."
                if len(result["summary"]) > 150
                else result["summary"]
            )
            print(f"   Summary: {summary_preview}")
        print()
