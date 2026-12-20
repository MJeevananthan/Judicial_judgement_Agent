import gradio as gr

from config.settings import COURTS


RESULT_TABS = [
    ("Similarities", "Common Legal Principles", "Similarities will appear here."),
    ("Differences", "Key Differences", "Differences will appear here."),
    ("Legal Reasoning", "Court Reasoning", "Legal reasoning will appear here."),
]


def _judgment_card(title, upload_label):
    with gr.Column(elem_classes=["comparison-card"]):
        gr.HTML(f"<h3>{title}</h3>")
        file = gr.File(
            label=upload_label,
            show_label=False,
            file_types=[".pdf"],
            elem_classes=["upload-zone"],
            type="filepath"
        )
        court = gr.Dropdown(
            choices=["", *COURTS],
            value="",
            label="Court (optional)"
        )
    return file, court


def create_comparison_page():

    with gr.Column(
        visible=False,
        elem_classes=["content-panel", "comparison-page"]
    ) as page:

        gr.HTML("""
        <div class="comparison-header">
            <span class="section-label">Legal Research</span>
            <h1 class="page-title">Judgment Comparison</h1>
            <p class="page-description">
                Compare court decisions and identify similarities,
                differences and legal reasoning.
            </p>
        </div>
        """)

        with gr.Row():
            judgment_a, court_a = _judgment_card("Judgment A", "Upload First Judgment")
            judgment_b, court_b = _judgment_card("Judgment B", "Upload Second Judgment")

        compare_btn = gr.Button(
            "Compare Judgments",
            elem_classes=["compare-button"]
        )

        comparison_status = gr.Markdown(
            "Upload two judgments to prepare for comparison.",
            elem_classes=["status-callout"]
        )

        gr.HTML("""
        <div class="comparison-results-heading">
            <span class="section-label">Comparison Output</span>
            <h2>Comparative Analysis</h2>
        </div>
        """)

        outputs = []
        with gr.Tabs():
            for tab, label, placeholder in RESULT_TABS:
                with gr.Tab(tab):
                    outputs.append(gr.Textbox(
                        label=label,
                        lines=10,
                        interactive=False,
                        placeholder=placeholder,
                        elem_classes=["out-box"]
                    ))

    # COMPARISON HANDLER  (PDF extraction + Gemini comparative analysis)
    def compare_judgments(file_a, file_b, court1, court2):

        from modules.comparison import compare_files

        if not file_a or not file_b:
            return "Please upload both judgment PDFs.", "", "", ""

        try:
            status, similarities, differences, reasoning = compare_files(
                file_a, file_b, court_a=court1, court_b=court2
            )
        except FileNotFoundError as exc:
            return f"Upload error: {exc}", "", "", ""
        except ValueError as exc:
            return f"Document error: {exc}", "", "", ""
        except Exception as exc:
            return f"Comparison failed: {exc}", "", "", ""

        return status, similarities, differences, reasoning

    compare_btn.click(
        fn=compare_judgments,
        inputs=[judgment_a, judgment_b, court_a, court_b],
        outputs=[comparison_status, *outputs]
    )

    return page
