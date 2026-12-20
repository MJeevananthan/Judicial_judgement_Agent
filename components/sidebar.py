import gradio as gr

from components.icons import emblem
from config.settings import APP_NAME, APP_TAGLINE


MENU_ITEMS = [
    ("Home", "home"),
    ("Summarize Judgment", "summarize"),
    ("Ask Questions", "chatbot"),
    ("Case Search", "case_search"),
    ("Acts & Sections", "analytics"),
    ("Court Comparison", "comparison"),
    ("Settings", "settings"),
]

# shown only after an admin signs in
ADMIN_ITEM = ("Admin Panel", "admin")


def brand_html():
    """Emblem + name block, shared by the sidebar and the login screen."""
    return f"""
    <div class="brand-section">
        <div class="brand-emblem">{emblem(112)}</div>
        <h1>{APP_NAME}</h1>
        <p>{APP_TAGLINE}</p>
        <div class="brand-divider"></div>
    </div>
    """


QUOTE_HTML = """
<div class="sidebar-quote">
    <span class="quote-mark">&ldquo;</span>
    <p>Justice Delayed<br>is Justice Denied.</p>
    <div class="quote-rule"></div>
</div>
"""


def create_sidebar():
    """Dark sidebar: emblem, navigation, quote card, dark-mode switch, logout.

    Returns (nav_buttons, dark_toggle, logout_btn).
    """

    gr.HTML(brand_html())

    nav_buttons = {}

    with gr.Column(elem_classes=["nav-group"], min_width=0):
        for index, (label, key) in enumerate(MENU_ITEMS + [ADMIN_ITEM]):
            classes = ["nav-btn", f"nav-{key}"] + (["active"] if index == 0 else [])
            nav_buttons[key] = gr.Button(
                label,
                elem_classes=classes,
                variant="secondary",
                visible=(key != "admin"),
            )

    gr.HTML(QUOTE_HTML)

    dark_toggle = gr.Checkbox(
        value=False,
        label="Dark Mode",
        container=False,
        elem_classes=["theme-toggle"]
    )

    logout_btn = gr.Button("Logout", elem_classes=["logout-btn"])

    return nav_buttons, dark_toggle, logout_btn
