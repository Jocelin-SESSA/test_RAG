import csv
import json
import numpy as np
from pathlib import Path
from typing import TypedDict
from .utils.types import Speciality
from .utils.paths import (
    GET_LIST_DATA_PATH,
    GET_PDFS_DATA_PATH,
    GET_SUMMARIES_DATA_PATH,
    GET_EMBEDDINGS_DATA_PATH,
)
from .utils.gemini import gemini_client
from google.genai import types


class LoadedSource(TypedDict):
    slug: str
    name: str
    speciality: str
    pdf_url: str
    pdf_path: str
    summary: str | None
    embedding: list[float] | None


def load_all_data():
    """
    Charge la liste des sources depuis `data/list.json` et construit
    des objets `LoadedSource` en ajoutant chemins locaux si disponibles.

    Retourne une liste de `LoadedSource` contenant métadonnées et chemins.
    """
    with open(GET_LIST_DATA_PATH, "r", encoding="utf-8") as file:
        specialities: list[Speciality] = json.load(file)

    loaded_sources: list[LoadedSource] = []

    for speciality in specialities:
        speciality_name = speciality["name"]

        for source in speciality["sources"]:
            slug = source["slug"]

            # Load summary if exists (optional)
            summary_path = GET_SUMMARIES_DATA_PATH / f"{slug}.txt"
            summary = None
            if summary_path.exists():
                with open(summary_path, "r", encoding="utf-8") as file:
                    summary = file.read()

            # Load embedding if exists (optional)
            embedding_path = GET_EMBEDDINGS_DATA_PATH / f"{slug}.json"
            embedding = None
            if embedding_path.exists():
                with open(embedding_path, "r", encoding="utf-8") as file:
                    embedding_data = json.load(file)
                    embedding = embedding_data.get("embedding")

            # Construct full PDF path (local filesystem)
            pdf_path = str(GET_PDFS_DATA_PATH / f"{slug}.pdf")

            loaded_source: LoadedSource = {
                "slug": slug,
                "name": source["name"],
                "speciality": speciality_name,
                "pdf_url": source.get("pdf_url", ""),
                "pdf_path": pdf_path,
                "summary": summary,
                "embedding": embedding,
            }

            loaded_sources.append(loaded_source)

    return loaded_sources


def cosine_similarity(vec1: list[float], vec2: list[float]):
    arr1 = np.array(vec1)
    arr2 = np.array(vec2)

    dot_product = np.dot(arr1, arr2)
    norm1 = np.linalg.norm(arr1)
    norm2 = np.linalg.norm(arr2)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    return float(dot_product / (norm1 * norm2))


def embed_query(query: str):
    response = gemini_client.models.embed_content(
        model="gemini-embedding-001",
        contents=[query],
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
    )

    if response.embeddings is None or len(response.embeddings) == 0:
        raise ValueError("No embeddings returned from the model.")
    embedding_values = response.embeddings[0].values
    if not embedding_values:
        raise ValueError("Empty embedding values returned from the model.")
    return embedding_values


def export_list_csv(sources: list[LoadedSource] | None = None, csv_path: str | Path = "data/list.csv"):
    """
    Exporte les métadonnées des sources en CSV.

    Colonnes écrites : `slug,name,speciality,pdf_url,pdf_path,has_summary,has_embedding`.
    Si `sources` est None, charge les données via `load_all_data()`.

    Retourne le chemin `Path` du fichier CSV écrit.
    """
    if sources is None:
        sources = load_all_data()

    csv_path = Path(csv_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "slug",
            "name",
            "speciality",
            "pdf_url",
            "pdf_path",
            "has_summary",
            "has_embedding",
        ])

        for s in sources:
            writer.writerow(
                [
                    s.get("slug", ""),
                    s.get("name", ""),
                    s.get("speciality", ""),
                    s.get("pdf_url", ""),
                    s.get("pdf_path", ""),
                    bool(s.get("summary")),
                    bool(s.get("embedding")),
                ]
            )

    return csv_path


class SearchResult(TypedDict):
    slug: str
    name: str
    speciality: str
    pdf_url: str
    pdf_path: str
    summary: str | None
    similarity: float


def search(
    query: str, sources: list[LoadedSource] | None = None, top_k: int | None = None
):
    # Load sources if not provided
    if sources is None:
        sources = load_all_data()

    # Filter sources that have embeddings
    sources_with_embeddings = [s for s in sources if s["embedding"] is not None]

    if not sources_with_embeddings:
        print("⚠️  No sources with embeddings found. Run embedding generation first.")
        return_value: list[SearchResult] = []
        return return_value

    # Embed the query
    print(f"🔍 Searching for: {query}")
    query_embedding = embed_query(query)

    # Calculate similarities
    results: list[SearchResult] = []
    for source in sources_with_embeddings:
        embedding = source["embedding"]
        if embedding is None:
            continue
        similarity = cosine_similarity(query_embedding, embedding)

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

    # Sort by similarity (highest first)
    results.sort(key=lambda x: x["similarity"], reverse=True)

    # Return top_k if specified
    if top_k is not None:
        results = results[:top_k]

    return results


def print_search_results(results: list[SearchResult], max_results: int = 10):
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
