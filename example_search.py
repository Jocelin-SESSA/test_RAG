#!/usr/bin/env python3
"""
Example script showing how to use the load_data module for vector search.

Before running this script, make sure to:
1. Download PDFs: uv run python -c "from ailesson.prepare_data.download_data import get_list, get_pdfs; get_pdfs(get_list())"
2. Generate summaries: uv run python -c "from ailesson.prepare_data.download_data import get_list; from ailesson.prepare_data.preprocess_data.summarize import summarize; summarize(get_list())"
3. Generate embeddings: uv run python -c "from ailesson.prepare_data.download_data import get_list; from ailesson.prepare_data.preprocess_data.embed import embed_summaries; embed_summaries(get_list())"
"""

from ailesson.load_data import load_all_data, search, print_search_results

# Example query
query = "Un patient se présente avec des symptômes de fatigue et de maux de tête. Quels examens complémentaires sont recommandés pour évaluer son état cardiovasculaire ?"

# Load all data (this only needs to be done once)
print("Loading data...")
sources = load_all_data()
print(f"✅ Loaded {len(sources)} sources")

# Check how many have embeddings
sources_with_embeddings = [s for s in sources if s["embedding"] is not None]
print(f"✅ {len(sources_with_embeddings)} sources have embeddings")

if len(sources_with_embeddings) == 0:
    print("\n⚠️  No embeddings found. Please run the embedding generation first.")
    print("Run: uv run python -c \"from ailesson.prepare_data.download_data import get_list; from ailesson.prepare_data.preprocess_data.embed import embed_summaries; embed_summaries(get_list())\"")
else:
    # Perform search
    results = search(query, sources=sources, top_k=5)

    # Print results
    print_search_results(results, max_results=5)
