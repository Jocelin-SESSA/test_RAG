import gradio as gr
from gradio import themes
import pandas as pd
from .load_data import load_all_data, search


def load_embeddings():
    """Load all data with embeddings at startup."""
    print("🔄 Loading data and embeddings...")
    sources = load_all_data()

    # Filter sources that have embeddings
    sources_with_embeddings = [s for s in sources if s["embedding"] is not None]

    print(f"✅ Loaded {len(sources)} total sources")
    print(f"✅ {len(sources_with_embeddings)} sources have embeddings")

    if len(sources_with_embeddings) == 0:
        print("\n⚠️  WARNING: No embeddings found!")
        print("Please run embedding generation first:")
        print(
            'uv run python -c "from ailesson.prepare_data.download_data import get_list; from ailesson.prepare_data.preprocess_data.embed import embed_summaries; embed_summaries(get_list())"'
        )

    return sources


def organize_ranked_results(query: str, embeddings: list, top_k: int) -> pd.DataFrame:
    """
    Rank documents based on query and return results as a DataFrame.

    Args:
        query: The search query
        embeddings: Pre-loaded sources with embeddings
        top_k: Number of top results to return

    Returns:
        DataFrame with ranked results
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

    # Perform search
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

    # Organize results into a DataFrame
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


# Load embeddings at module level (once at startup)
loaded_embeddings = load_embeddings()


# Build Gradio interface
with gr.Blocks(theme=themes.Soft()) as demo:
    # Register embeddings as a Gradio State within the Blocks context
    embeddings_state = gr.State(loaded_embeddings)

    gr.Markdown(
        """
        # 🏥 RAG Medical Document Search
        Enter a medical query to find the most relevant documents from the HUG primary care strategies knowledge base.

        **Example queries:**
        - "Un patient se présente avec des symptômes de fatigue et de maux de tête. Quels examens sont recommandés?"
        - "Quelles sont les recommandations pour le traitement du diabète de type 2?"
        - "Comment diagnostiquer une insuffisance cardiaque?"
        """
    )

    with gr.Row():
        with gr.Column(scale=3):
            # Input component for the query
            query_input = gr.Textbox(
                label="Medical Query",
                placeholder="e.g., 'Quelles sont les stratégies pour la prise en charge de l'hypertension?'",
                lines=3,
            )
            # Input component for top_k
            top_k_slider = gr.Slider(
                minimum=1,
                maximum=20,
                value=10,
                step=1,
                label="Number of Documents (Top K)",
            )
            # Button to submit
            submit_btn = gr.Button("🔍 Search Documents", variant="primary")

            # Clear button
            clear_btn = gr.Button("Clear", variant="secondary")

        with gr.Column(scale=5):
            # Output component for the DataFrame
            output_dataframe = gr.DataFrame(
                label="Ranked Documents",
                headers=[
                    "Rank",
                    "Name",
                    "Speciality",
                    "Score",
                    "PDF Path",
                    "Summary Preview",
                ],
                datatype=["number", "str", "str", "number", "str", "str"],
                interactive=False,  # User cannot edit the resulting table
                wrap=True,
            )

    # Example queries
    gr.Markdown("### 💡 Example Queries")
    with gr.Row():
        example_1 = gr.Button("Cardiovascular Symptoms", size="sm")
        example_2 = gr.Button("Diabetes Management", size="sm")
        example_3 = gr.Button("Chronic Cough", size="sm")

    # Wire up the components
    submit_btn.click(
        fn=organize_ranked_results,
        inputs=[query_input, embeddings_state, top_k_slider],
        outputs=output_dataframe,
    )

    # Clear button functionality
    clear_btn.click(
        fn=lambda: (
            "",
            pd.DataFrame(
                columns=[
                    "Rank",
                    "Name",
                    "Speciality",
                    "Score",
                    "PDF Path",
                    "Summary Preview",
                ]
            ),
        ),
        inputs=None,
        outputs=[query_input, output_dataframe],
    )

    # Example query buttons
    example_1.click(
        fn=lambda: "Un patient se présente avec des symptômes de fatigue et de maux de tête. Quels examens complémentaires sont recommandés pour évaluer son état cardiovasculaire?",
        inputs=None,
        outputs=query_input,
    )

    example_2.click(
        fn=lambda: "Quelles sont les recommandations pour la prise en charge du diabète de type 2?",
        inputs=None,
        outputs=query_input,
    )

    example_3.click(
        fn=lambda: "Comment évaluer et traiter une toux chronique chez un patient adulte?",
        inputs=None,
        outputs=query_input,
    )


def launch(share: bool = False, **kwargs):
    """
    Launch the Gradio interface.

    Args:
        share: If True, create a public link
        **kwargs: Additional arguments to pass to demo.launch()
    """
    demo.launch(share=share, **kwargs)


if __name__ == "__main__":
    # Launch the Gradio app
    demo.launch()
