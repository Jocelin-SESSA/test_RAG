from ...utils.types import Speciality
from ...utils.paths import GET_PDFS_DATA_PATH, GET_SUMMARIES_DATA_PATH
from ...utils.gemini import gemini_client
from google.genai import types
import time

SUMMARY_PROMPT = """
Tu es un analyste médical expert. Ta tâche est de générer un résumé factuel dense du document médical suivant, qui sera utilisé pour créer un "embedding" vectoriel pour un système de recherche RAG.

Le résumé doit être un unique paragraphe dense de texte brut. N'utilise pas de langage conversationnel, de phrases d'introduction, de markdown, de gras, d'italique ou de listes.

Ton résumé doit être une synthèse de ces quatre domaines principaux :

Définition de la Condition : Quelle est la définition ou la description de la condition clinique et de ses classifications (par ex., Insuffisance Cardiaque, IC-FEr vs IC-FEp) ?

Symptômes Principaux : Quels sont les symptômes typiques ou signes cliniques mentionnés (par ex., Dyspnée, œdèmes, fatigue) ?

Population Cible : Quel est le groupe de patients cible pour cette stratégie (par ex., "Patients symptomatiques," "Patients avec FEVG ≤ 40%") ?

Recommandations Clés : Quelles sont les actions diagnostiques et thérapeutiques les plus critiques recommandées (par ex., "Quadri-thérapie avec IEC/ARNI, bêta-bloquants, ISGLT2," "Critères de diagnostic incluant peptides natriurétiques et ECG") ?

Concentre-toi sur la synthèse de ces points spécifiques dans le paragraphe de texte brut.
"""


def summarize(specialities: list[Speciality]):
    """Generate summaries for all PDFs using Gemini API."""
    GET_SUMMARIES_DATA_PATH.mkdir(parents=True, exist_ok=True)

    total_sources = sum(len(spec["sources"]) for spec in specialities)
    summarized = 0
    skipped = 0
    failed = 0

    print(f"Starting summarization of {total_sources} PDFs...")

    for speciality in specialities:
        for source in speciality["sources"]:
            slug = source["slug"]
            summary_path = GET_SUMMARIES_DATA_PATH / f"{slug}.txt"
            pdf_path = GET_PDFS_DATA_PATH / f"{slug}.pdf"

            # Skip if summary already exists
            if summary_path.exists():
                skipped += 1
                print(f"  ⏭️  Skipping {slug} (summary already exists)")
                continue

            if not pdf_path.exists():
                failed += 1
                print(f"  ❌ PDF not found for {slug}")
                continue

            try:
                print(f"  🤖 Summarizing {slug}...")

                with open(pdf_path, "rb") as f:
                    doc_data = f.read()

                response = gemini_client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=[
                        types.Part.from_bytes(
                            data=doc_data,
                            mime_type="application/pdf",
                        ),
                        SUMMARY_PROMPT,
                    ],
                )

                summary = response.text
                if not summary:
                    raise ValueError("Empty summary received from Gemini API")

                with open(summary_path, "w", encoding="utf-8") as f:
                    f.write(summary)

                summarized += 1
                print(f"  ✅ Summarized {slug}")

            except Exception as e:
                failed += 1
                print(f"  ❌ Failed to summarize {slug}: {e}")
            time.sleep(2)

    print("\nSummarization complete!")
    print(f"  Summarized: {summarized}")
    print(f"  Skipped: {skipped}")
    print(f"  Failed: {failed}")

    return {"summarized": summarized, "skipped": skipped, "failed": failed}
