import gradio as gr

from components.icons import icon
from config.settings import APP_NAME


def _stat(icon_name, value, label):
    return f"""
    <div class="stat-card">
        <div class="ico-chip">{icon(icon_name, 26, 1.6)}</div>
        <h2>{value}</h2>
        <p>{label}</p>
    </div>
    """


def _feature(icon_name, title, text):
    return f"""
    <div class="dashboard-card">
        <div class="ico-chip">{icon(icon_name, 26, 1.6)}</div>
        <h3>{title}</h3>
        <p>{text}</p>
        <span class="explore">Explore feature</span>
    </div>
    """


def _activity(icon_name, title, text, status):
    return f"""
    <div class="activity-card">
        <div class="ico-chip">{icon(icon_name, 22, 1.7)}</div>
        <div>
            <h4>{title}</h4>
            <p>{text}</p>
        </div>
        <span class="activity-status">{status}</span>
    </div>
    """


def create_home_page():

    with gr.Column(
        visible=True,
        elem_classes=["content-panel", "home-page"]
    ) as home:

        # WELCOME
        gr.HTML(f"""
        <div class="welcome-section">
            <span class="welcome-label">Your Intelligent Legal Companion</span>
            <h1 class="page-title">Welcome to {APP_NAME}</h1>
            <p class="welcome-description">
                Understand judgments, explore legal concepts,
                and simplify your legal research with AI.
            </p>
        </div>
        """)

        # STATISTICS
        with gr.Row():
            gr.HTML(_stat("book", "120+", "Judgments Available"))
            gr.HTML(_stat("doc", "45+", "Documents Analysed"))
            gr.HTML(_stat("scales", "25+", "Legal Topics"))
            gr.HTML(_stat("search", "80+", "Case Searches"))

        gr.HTML(f"""
        <div class="section-heading">
            <h2>Explore {APP_NAME}</h2>
            <p>Choose a service to get started.</p>
        </div>
        """)

        # MAIN FEATURES
        with gr.Row():
            with gr.Column():
                gr.HTML(_feature(
                    "doc", "Judgment Summarization",
                    "Upload lengthy court judgments and understand "
                    "their important legal points."))
            with gr.Column():
                gr.HTML(_feature(
                    "chat", "Legal AI Assistant",
                    "Ask legal questions and receive contextual "
                    "AI-generated answers."))

        with gr.Row():
            with gr.Column():
                gr.HTML(_feature(
                    "search", "Case Law Search",
                    "Search and explore relevant court judgments."))
            with gr.Column():
                gr.HTML(_feature(
                    "chart", "Legal Analytics",
                    "Explore Act and Section analysis with useful "
                    "legal insights."))

        # RECENT ACTIVITY
        gr.HTML("""
        <div class="section-heading">
            <h2>Recent Activities</h2>
            <p>Your recent legal research workspace.</p>
        </div>
        """)

        gr.HTML(
            _activity("doc", "Judgment Analysis",
                      "Recently analysed document", "Completed")
            + _activity("chat", "Legal Research",
                        "Previous chatbot conversation", "Available")
        )

    return home
