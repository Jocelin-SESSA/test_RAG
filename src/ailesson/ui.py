"""
This module provides a Gradio user interface for the medical document search application.
"""

import gradio as gr
import pandas as pd
from gradio import themes
from .load_data import load_all_data
from .ui_logic import organize_ranked_results


def load_embeddings():
    """
    Load all data with embeddings at startup.

    Returns:
        A list of all loaded sources.
    """
    print("🔄 Loading data and embeddings...")
    sources = load_all_data()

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


loaded_embeddings = load_embeddings()

with gr.Blocks(theme=themes.Soft()) as demo:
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
            query_input = gr.Textbox(
                label="Medical Query",
                placeholder="e.g., 'Quelles sont les stratégies pour la prise en charge de l'hypertension?'",
                lines=3,
            )
            top_k_slider = gr.Slider(
                minimum=1,
                maximum=20,
                value=10,
                step=1,
                label="Number of Documents (Top K)",
            )
            submit_btn = gr.Button("🔍 Search Documents", variant="primary")
            clear_btn = gr.Button("Clear", variant="secondary")

        with gr.Column(scale=5):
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
                interactive=False,
                wrap=True,
            )

    gr.Markdown("### 💡 Example Queries")
    with gr.Row():
        example_1 = gr.Button("Cardiovascular Symptoms", size="sm")
        example_2 = gr.Button("Diabetes Management", size="sm")
        example_3 = gr.Button("Chronic Cough", size="sm")

    submit_btn.click(
        fn=organize_ranked_results,
        inputs=[query_input, embeddings_state, top_k_slider],
        outputs=output_dataframe,
    )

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
        share: If True, create a public link.
        **kwargs: Additional arguments to pass to demo.launch().
    """
    demo.launch(share=share, **kwargs)


if __name__ == "__main__":
    demo.launch()
