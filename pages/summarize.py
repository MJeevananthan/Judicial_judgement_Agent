import html
from pathlib import Path

import gradio as gr

from components.icons import icon
from config.settings import COURTS, CATEGORIES


def render_summary(court=None, case_no=None, date=None, category=None, text=None):

    chips = "".join(
        f'<span class="meta-chip"><b>{label}</b>{html.escape(str(value))}</span>'
        for label, value in (
            ("Court", court), ("Case No.", case_no),
            ("Date", date), ("Category", category)
        ) if value
    )
    chips = f'<div class="meta-chips">{chips}</div>' if chips else ""

    if text:
        paragraphs = "".join(
            f"<p>{html.escape(p)}</p>" for p in text.split("\n") if p.strip()
        )
        body = f'<div class="summary-body">{paragraphs}</div>'
    else:
        skeleton = '<div class="skel"></div><div class="skel"></div><div class="skel short"></div>'
        body = f"""
        <div class="summary-grid">
            <div class="summary-block"><h4>Facts of the Case</h4>{skeleton}</div>
            <div class="summary-block"><h4>Legal Issues</h4>{skeleton}</div>
            <div class="summary-block"><h4>Court's Decision</h4>{skeleton}</div>
        </div>"""

    return f"""
    <div class="summary-card">
        <div class="summary-head">
            <span class="ico-chip">{icon("doc", 24, 1.6)}</span>
            <div>
                <h3>Executive Summary</h3>
                <p>AI-generated overview of the uploaded judgment</p>
            </div>
        </div>
        {chips}
        {body}
    </div>
    """


def create_summarize_page():

    with gr.Column(
        visible=False,
        elem_classes=["content-panel", "summarize-page"]
    ) as page:

        # PAGE HEADER
        gr.HTML("""
        <div class="analysis-header">
            <div>
                <span class="section-label">Legal Intelligence</span>
                <h1 class="page-title">Judgment Summarization</h1>
                <p class="page-description">
                    Upload court judgments and extract meaningful legal insights.
                </p>
            </div>
            <div class="analysis-badge">● AI Analysis</div>
        </div>
        """)

        # DOCUMENT UPLOAD
        with gr.Column(elem_classes=["upload-wrapper"]):

            gr.HTML("""
            <div class="upload-heading">
                <h3>Document Information</h3>
                <p>Upload a court judgment in PDF format.</p>
            </div>
            """)

            pdf_file = gr.File(
                label="Upload Judgment PDF",
                show_label=False,
                file_types=[".pdf"],
                file_count="single",
                elem_classes=["upload-zone"],
                type="filepath"
            )

            file_info = gr.Markdown(
                "No document selected",
                elem_classes=["file-info"]
            )

        # CASE DETAILS
        with gr.Accordion("Case Information", open=False):

            with gr.Row():
                court = gr.Dropdown(
                    choices=[*COURTS, "Other High Court"],
                    label="Court"
                )
                case_number = gr.Textbox(
                    label="Case Number",
                    placeholder="Enter case number"
                )

            with gr.Row():
                judgment_date = gr.Textbox(
                    label="Judgment Date",
                    placeholder="DD/MM/YYYY"
                )
                case_category = gr.Dropdown(
                    choices=[*CATEGORIES, "Other"],
                    label="Case Category"
                )

        analyze_btn = gr.Button(
            "Analyse Judgment",
            elem_classes=["analyze-button"]
        )

        status = gr.Markdown(
            "Waiting for document upload.",
            elem_classes=["analysis-status"]
        )

        # PROCESSING ANIMATION
        gr.HTML(f"""
        <div class="processing-card">
            <div class="processing-animation">
                <div class="processing-ring"></div>
                <div class="processing-core">{icon("scales", 30, 1.6)}</div>
            </div>
            <h3>Legal Intelligence Engine</h3>
            <p>
                Connected to the Gemini summarization backend.
                Upload a judgment PDF and press Analyse Judgment.
            </p>
            <div class="processing-line"><span></span></div>
            <small>AI BACKEND CONNECTED</small>
        </div>
        """)

        # RESULTS SECTION
        gr.HTML("""
        <div class="results-heading">
            <span class="section-label">Analysis Output</span>
            <h2>Judgment Insights</h2>
            <p>AI-generated legal analysis will appear here.</p>
        </div>
        """)

        with gr.Tabs():

            with gr.Tab("Judgment Summary"):
                summary_output = gr.HTML(render_summary())

            with gr.Tab("Key Findings"):
                gr.Markdown("Legal findings will appear here after analysis.")

            with gr.Tab("Legal Citations"):
                gr.Dataframe(
                    headers=["Citation", "Page", "Paragraph"],
                    datatype=["str", "number", "number"],
                    value=[],
                    interactive=False,
                    label="Referenced Legal Paragraphs"
                )

    # -----------------------------------------------------------------
    # EVENTS  (connect the judgment-analysis backend in analyze_judgment)
    # -----------------------------------------------------------------

    def get_file_details(file):

        if not file:
            return "No document selected"

        path = Path(file)

        if not path.exists():
            return "Unable to access the uploaded document."

        size_kb = path.stat().st_size / 1024

        return (
            "### ✓ Document Uploaded Successfully\n\n"
            f"**File:** {path.name}\n\n"
            f"**Size:** {size_kb:.2f} KB\n\n"
            "**Format:** PDF"
        )

    def analyze_judgment(file, court, case_no, date, category):

        from modules.rag_service import summarize_document

        if not file:
            return "Please upload a judgment PDF first.", render_summary()

        try:
            summary = summarize_document(
                file,
                court=court,
                case_number=case_no,
                judgment_date=date,
                category=category,
            )
        except FileNotFoundError as exc:
            return f"Upload error: {exc}", render_summary(court, case_no, date, category)
        except ValueError as exc:
            return f"Document error: {exc}", render_summary(court, case_no, date, category)
        except Exception as exc:
            return f"Analysis failed: {exc}", render_summary(court, case_no, date, category)

        return (
            "Analysis complete — AI-generated summary is shown below.",
            render_summary(court, case_no, date, category, summary)
        )

    pdf_file.change(
        fn=get_file_details,
        inputs=pdf_file,
        outputs=file_info
    )

    analyze_btn.click(
        fn=analyze_judgment,
        inputs=[pdf_file, court, case_number, judgment_date, case_category],
        outputs=[status, summary_output]
    )

    return page
