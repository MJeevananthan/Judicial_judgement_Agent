import gradio as gr
import pandas as pd


STATS = [
    ("Total Judgments", "1,250+"),
    ("Legal Categories", "08"),
    ("Acts & Sections", "340+"),
    ("Courts Covered", "12"),
]

CATEGORY_DATA = pd.DataFrame({
    "Category": ["Civil", "Criminal", "Corporate", "Constitutional"],
    "Cases": [45, 70, 30, 55],
})

TREND_DATA = pd.DataFrame({
    "Year": ["2022", "2023", "2024", "2025", "2026"],
    "Judgments": [35, 48, 60, 75, 90],
})


def _search_act(query):
    # semantic search over indexed judgments citing the Act/Section
    if not query or not query.strip():
        return "Please enter an Act or Section."

    from modules.rag_service import search_cases

    try:
        results = search_cases(query.strip(), top_k=5)
    except Exception:
        results = []

    if not results:
        return (
            "No indexed judgments reference this Act or Section yet. "
            "Build the FAISS index first (see the README run order)."
        )

    lines = [f"**Judgments referencing {query.strip()}:**", ""]
    for r in results:
        lines.append(
            f"- **{r.get('case_number') or r.get('doc_id', 'Judgment')}** — "
            f"{r.get('court_name', '')} ({r.get('judgment_date', '')})"
        )

    return "\n".join(lines)


def create_analytics_page():

    with gr.Column(
        visible=False,
        elem_classes=["content-panel", "analytics-page"]
    ) as page:

        gr.HTML("""
        <div class="analytics-header">
            <span class="section-label">Legal Intelligence</span>
            <h1 class="page-title">Legal Analytics</h1>
            <p class="page-description">
                Explore legal trends, court statistics and legislative insights.
            </p>
        </div>
        """)

        # STATISTICS
        with gr.Row(elem_classes=["analytics-stats"]):
            for label, value in STATS:
                with gr.Column(elem_classes=["analytics-card"]):
                    gr.HTML(f"""
                    <span>{label}</span>
                    <h2>{value}</h2>
                    <small>Sample dashboard value</small>
                    """)

        # CHARTS
        gr.HTML("""
        <div class="analytics-section-heading">
            <span class="section-label">Data Insights</span>
            <h2>Judgment Overview</h2>
        </div>
        """)

        with gr.Row(elem_classes=["analytics-charts"]):

            with gr.Column(elem_classes=["analytics-chart-card"]):
                gr.HTML("<h3>Judgments by Category</h3><p>Illustrative distribution</p>")
                gr.BarPlot(
                    value=CATEGORY_DATA,
                    x="Category",
                    y="Cases",
                    title="",
                    tooltip=["Category", "Cases"],
                    show_label=False
                )

            with gr.Column(elem_classes=["analytics-chart-card"]):
                gr.HTML("<h3>Judgment Trends</h3><p>Illustrative yearly comparison</p>")
                gr.LinePlot(
                    value=TREND_DATA,
                    x="Year",
                    y="Judgments",
                    title="",
                    show_label=False
                )

        # ACTS AND SECTIONS
        gr.HTML("""
        <div class="analytics-section-heading">
            <span class="section-label">Legislative Insights</span>
            <h2>Acts & Sections Analysis</h2>
        </div>
        """)

        with gr.Row(elem_classes=["analytics-search-row"]):
            act_search = gr.Textbox(
                label="Search Act or Section",
                placeholder="Example: Article 21, IPC Section 302"
            )
            act_search_btn = gr.Button(
                "Search",
                elem_classes=["analytics-search-button"]
            )

        act_result = gr.Markdown("Search an Act or Section to view its analysis.")

        gr.Markdown("● Analytics database connection pending.")

    gr.on(
        triggers=[act_search_btn.click, act_search.submit],
        fn=_search_act,
        inputs=act_search,
        outputs=act_result
    )

    return page
