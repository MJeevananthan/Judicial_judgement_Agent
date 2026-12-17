"""
Login screen with two separate gateways
---------------------------------------
* User Login   -> normal users (sign in or create a new user account)
* Admin Login  -> administrators only (admin accounts are created by an
                  existing admin from the Admin Panel, never by sign-up)

Open the admin gateway directly with:  http://127.0.0.1:7860/?gateway=admin
"""

import gradio as gr

from components.icons import icon
from components.sidebar import brand_html, QUOTE_HTML
from config.settings import APP_NAME, DISCLAIMER


FEATURES = [
    ("doc", "Summarise lengthy court judgments"),
    ("chat", "Ask legal questions in plain language"),
    ("search", "Search and compare case law"),
]


def _brand_panel():
    features = "".join(
        f'<li><span class="ico-chip">{icon(name, 20, 1.7)}</span>{text}</li>'
        for name, text in FEATURES
    )
    return f"""
    {brand_html()}
    <ul class="login-features">{features}</ul>
    {QUOTE_HTML}
    """


def create_login_page():
    """Builds the login screen. Returns a dict of components for app.py to wire."""

    c = {}

    with gr.Column(visible=True, elem_classes=["login-screen"]) as c["view"]:

        with gr.Row(elem_classes=["login-shell"], equal_height=True):

            # LEFT: brand panel (same look as the sidebar)
            with gr.Column(min_width=0, elem_classes=["login-brand"]):
                gr.HTML(_brand_panel())

            # RIGHT: the two gateways
            with gr.Column(min_width=0, elem_classes=["login-form"]):

                gr.HTML(f"""
                <div class="login-head">
                    <span class="section-label">Secure Access</span>
                    <h1 class="page-title">Sign in to {APP_NAME}</h1>
                    <p class="page-description">Choose your gateway to continue.</p>
                </div>
                """)

                with gr.Tabs(selected="user", elem_classes=["login-tabs"]) as c["tabs"]:

                    # ---------------- USER GATEWAY ----------------
                    with gr.Tab("User Login", id="user"):

                        with gr.Column(elem_classes=["gateway-body"]) as c["signin_box"]:
                            c["user_username"] = gr.Textbox(
                                label="Username", placeholder="Enter your username")
                            c["user_password"] = gr.Textbox(
                                label="Password", type="password", placeholder="Enter your password")
                            c["user_login_btn"] = gr.Button(
                                "Sign In", elem_classes=["login-button"])
                            c["to_signup_btn"] = gr.Button(
                                f"New to {APP_NAME}? Create an account",
                                elem_classes=["link-button"])

                        with gr.Column(visible=False, elem_classes=["gateway-body"]) as c["signup_box"]:
                            c["su_name"] = gr.Textbox(
                                label="Full Name", placeholder="Your full name")
                            c["su_username"] = gr.Textbox(
                                label="Username", placeholder="3-32 characters: letters, numbers, _ or .")
                            with gr.Row():
                                c["su_password"] = gr.Textbox(
                                    label="Password", type="password", placeholder="Min. 8 chars, letters + numbers")
                                c["su_confirm"] = gr.Textbox(
                                    label="Confirm Password", type="password", placeholder="Re-enter password")
                            c["signup_btn"] = gr.Button(
                                "Create Account", elem_classes=["login-button", "create-account-button"])
                            c["to_signin_btn"] = gr.Button(
                                "Already have an account? Sign in",
                                elem_classes=["link-button"])

                    # ---------------- ADMIN GATEWAY ----------------
                    with gr.Tab("Admin Login", id="admin"):

                        with gr.Column(elem_classes=["gateway-body"]):
                            gr.HTML(f"""
                            <div class="gateway-note">
                                <span class="ico-chip">{icon("shield", 22, 1.7)}</span>
                                <div>
                                    <b>Restricted administrator gateway</b>
                                    <p>Admin accounts are created only by an existing
                                    admin from the Admin Panel.</p>
                                </div>
                            </div>
                            """)
                            c["admin_username"] = gr.Textbox(
                                label="Admin Username", placeholder="Enter admin username")
                            c["admin_password"] = gr.Textbox(
                                label="Admin Password", type="password", placeholder="Enter admin password")
                            c["admin_login_btn"] = gr.Button(
                                "Sign In as Admin", elem_classes=["login-button", "admin-login-button"])

                c["alert"] = gr.HTML("")

                gr.HTML(f'<div class="chat-disclaimer login-disclaimer">{DISCLAIMER}</div>')

    return c
