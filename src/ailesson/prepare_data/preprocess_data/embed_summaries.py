import json
from ...utils.types import Speciality
from ...utils.paths import GET_SUMMARIES_DATA_PATH, GET_EMBEDDINGS_DATA_PATH
from ...utils.gemini import gemini_client
from google.genai import types


def embed_summaries(specialities: list[Speciality]):
    GET_EMBEDDINGS_DATA_PATH.mkdir(parents=True, exist_ok=True)

    total_sources = sum(len(spec["sources"]) for spec in specialities)
    embedded = 0
    skipped = 0
    failed = 0

    print(f"Starting embedding generation for {total_sources} summaries...")

    for speciality in specialities:
        for source in speciality["sources"]:
            slug = source["slug"]
            embedding_path = GET_EMBEDDINGS_DATA_PATH / f"{slug}.json"
            summary_path = GET_SUMMARIES_DATA_PATH / f"{slug}.txt"

            if embedding_path.exists():
                skipped += 1
                print(f"  ⏭️  Skipping {slug} (embedding already exists)")
                continue

            if not summary_path.exists():
                failed += 1
                print(f"  ❌ Summary not found for {slug}")
                continue

            try:
                print(f"  🔢 Embedding {slug}...")

                with open(summary_path, "r", encoding="utf-8") as file:
                    summary = file.read()

                response = gemini_client.models.embed_content(
                    model="gemini-embedding-001",
                    contents=[summary],
                    config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
                )

                if response.embeddings is None or len(response.embeddings) == 0:
                    raise ValueError("No embeddings returned from the model.")

                embedding_values = response.embeddings[0].values

                embedding_data = {
                    "slug": slug,
                    "name": source["name"],
                    "pdf_url": source["pdf_url"],
                    "embedding": embedding_values,
                }

                with open(embedding_path, "w", encoding="utf-8") as file:
                    json.dump(embedding_data, file, ensure_ascii=False, indent=2)

                embedded += 1
                print(f"  ✅ Embedded {slug}")

            except Exception as e:
                failed += 1
                print(f"  ❌ Failed to embed {slug}: {e}")

    print("\nEmbedding generation complete!")
    print(f"  Embedded: {embedded}")
    print(f"  Skipped: {skipped}")
    print(f"  Failed: {failed}")

    return {"embedded": embedded, "skipped": skipped, "failed": failed}
