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
                    choices=["", *COURTS, "Other High Court"],
                    value="",
                    label="Court (optional — auto-detected from PDF)"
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
                findings_output = gr.Markdown(
                    "Legal findings will appear here after analysis."
                )

            with gr.Tab("Legal Citations"):
                citations_output = gr.Dataframe(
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

        from modules.pdf_utils          import pdf_to_text, detect_court
        from modules.court_classifier   import predict_court
        from modules.summarization      import generate_summary
        from modules.findings           import extract_key_findings, extract_citations

        empty_citations = []

        if not file:
            return (
                "Please upload a judgment PDF first.", render_summary(),
                "Legal findings will appear here after analysis.", empty_citations,
            )

        try:
            text = pdf_to_text(file)
        except FileNotFoundError as exc:
            msg = f"Upload error: {exc}"
            return msg, render_summary(court, case_no, date, category), msg, empty_citations
        except ValueError as exc:
            msg = f"Document error: {exc}"
            return msg, render_summary(court, case_no, date, category), msg, empty_citations
        except Exception as exc:
            msg = f"Analysis failed: {exc}"
            return msg, render_summary(court, case_no, date, category), msg, empty_citations

        # Resolve the deciding court.
        # Priority: trained RF classifier > letterhead/filename detection.
        # The user's dropdown selection is shown as a hint in the status
        # but we always trust the trained model over manual selection,
        # because users routinely leave the dropdown at its default value
        # (e.g. "Supreme Court of India") which is wrong for High Court PDFs.
        filename     = str(file).rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
        rf_court     = predict_court(text)
        rx_court     = detect_court(text, filename)
        resolved_court = rf_court or rx_court or court or ""

        user_mismatch = (
            court and resolved_court and
            court.lower() != resolved_court.lower()
        )
        mismatch_note = (
            f" (you selected **{court}** but the document appears to be from "
            f"**{resolved_court}** — using the detected court)"
            if user_mismatch else ""
        )

        meta = {
            "court"         : resolved_court,
            "case_number"   : case_no,
            "judgment_date" : date,
            "category"      : category,
        }

        try:
            summary = generate_summary(text, meta=meta)
        except Exception as exc:
            msg = f"Analysis failed: {exc}"
            return msg, render_summary(resolved_court, case_no, date, category), msg, empty_citations

        # Key findings (Gemini) — distinct, concise, with the deciding court.
        try:
            findings = extract_key_findings(text, court=resolved_court)
        except Exception as exc:
            findings = f"Key findings unavailable: {exc}"

        # Legal citations (regex scan page by page).
        try:
            citations = extract_citations(file)
        except Exception:
            citations = empty_citations

        court_note = resolved_court or "court not identified"

        return (
            f"Analysis complete — deciding court: **{court_note}**.{mismatch_note}",
            render_summary(resolved_court, case_no, date, category, summary),
            findings,
            citations,
        )

    pdf_file.change(
        fn=get_file_details,
        inputs=pdf_file,
        outputs=file_info
    )

    analyze_btn.click(
        fn=analyze_judgment,
        inputs=[pdf_file, court, case_number, judgment_date, case_category],
        outputs=[status, summary_output, findings_output, citations_output]
    )

    return page
