import html

import gradio as gr

from components.icons import icon
from config.settings import COURTS, CATEGORIES, YEARS


EMPTY_STATE = f"""
<div class="empty-results">
    <div class="empty-icon">{icon("scales", 30, 1.6)}</div>
    <h3>Find Relevant Judgments</h3>
    <p>Enter a legal keyword or case name to explore matching judgments.</p>
</div>
"""


def create_case_search_page():

    with gr.Column(
        visible=False,
        elem_classes=["content-panel", "case-search-page"]
    ) as page:

        gr.HTML("""
        <div class="search-header">
            <span class="section-label">Legal Research</span>
            <h1 class="page-title">Case Law Search</h1>
            <p class="page-description">
                Discover court judgments and explore legal precedents.
            </p>
        </div>
        """)

        with gr.Column(elem_classes=["case-search-box"]):

            search_input = gr.Textbox(
                label="Search Judgments",
                placeholder="Search by case name, citation, keyword or legal issue..."
            )

            with gr.Row():
                court_filter = gr.Dropdown(
                    choices=["All Courts", *COURTS],
                    value="All Courts",
                    label="Court"
                )
                category_filter = gr.Dropdown(
                    choices=["All Categories", *CATEGORIES],
                    value="All Categories",
                    label="Case Category"
                )
                year_filter = gr.Dropdown(
                    choices=["All Years", *YEARS],
                    value="All Years",
                    label="Year"
                )

            search_btn = gr.Button(
                "Search Judgments",
                elem_classes=["case-search-button"]
            )

        gr.HTML("""
        <div class="case-results-heading">
            <span class="section-label">Research Database</span>
            <h2>Search Results</h2>
        </div>
        """)

        results = gr.HTML(EMPTY_STATE)

        gr.Markdown("● Case law database connection pending.")

    # SEARCH HANDLER  (FAISS semantic search + metadata keyword fallback)
    def search_cases(query, court, category, year):

        from modules.rag_service import search_cases as run_search

        if not query or not query.strip():
            return """
            <div class="empty-results">
                <h3>Search query required</h3>
                <p>Please enter a case name or legal keyword.</p>
            </div>
            """

        try:
            results = run_search(query.strip(), court=court, year=year, top_k=5)
        except Exception:
            results = []

        if not results:
            return """
            <div class="empty-results">
                <div class="empty-icon">{}</div>
                <h3>No matching judgments found</h3>
                <p>No indexed judgment matches this search yet. Build the FAISS
                index first (see the README run order), then try again.</p>
            </div>
            """.format(icon("search", 30, 1.6))

        cards = []
        for r in results:
            case_no = html.escape(str(r.get("case_number") or r.get("doc_id") or "Judgment"))
            court_name = html.escape(str(r.get("court_name") or ""))
            date_val = html.escape(str(r.get("judgment_date") or ""))
            snippet = html.escape(" ".join(str(r.get("chunk_text") or "").split())[:300])
            cards.append(f"""
            <div class="summary-card">
                <div class="summary-head">
                    <div>
                        <h3>{case_no}</h3>
                        <p>{court_name} &nbsp;•&nbsp; {date_val}</p>
                    </div>
                </div>
                <div class="summary-body"><p>{snippet}…</p></div>
            </div>
            """)

        return '<div class="case-results">' + "".join(cards) + "</div>"

    gr.on(
        triggers=[search_btn.click, search_input.submit],
        fn=search_cases,
        inputs=[search_input, court_filter, category_filter, year_filter],
        outputs=results
    )

    return page
