from pathlib import Path

import gradio as gr

from components.alerts import alert
from components.icons import icon_css
from components.navbar import create_navbar, render_navbar
from components.sidebar import create_sidebar
from config.settings import APP_NAME
from services import auth

from pages.login import create_login_page
from pages.home import create_home_page
from pages.summarize import create_summarize_page
from pages.chatbot import create_chatbot_page
from pages.case_search import create_case_search_page
from pages.analytics import create_analytics_page
from pages.comparison import create_comparison_page
from pages.settings import create_settings_page
from pages.admin import create_admin_page, admin_overview


# =====================================
# PATHS, CSS, HEAD
# =====================================

BASE_DIR = Path(__file__).resolve().parent
ASSETS_PATH = BASE_DIR / "assets"

# main.css + icon masks generated from components/icons.py
CSS = (BASE_DIR / "styles" / "main.css").read_text(encoding="utf-8") + "\n" + icon_css()

HEAD = """
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#3b2e2b">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500;1,600&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
"""


# =====================================
# THEME (burgundy + stone)
# =====================================

WINE = gr.themes.Color(
    c50="#fbf1f2", c100="#f5dde0", c200="#e9bcc3", c300="#d98d99",
    c400="#c25f70", c500="#a43c50", c600="#86283c", c700="#6b1d30",
    c800="#5a1828", c900="#4a1322", c950="#2f0a14",
    name="wine"
)

THEME = gr.themes.Base(
    primary_hue=WINE,
    secondary_hue=gr.themes.colors.stone,
    neutral_hue=gr.themes.colors.stone,
)


# =====================================
# PAGES
# =====================================

PAGE_BUILDERS = {
    "home": create_home_page,
    "summarize": create_summarize_page,
    "chatbot": create_chatbot_page,
    "case_search": create_case_search_page,
    "analytics": create_analytics_page,
    "comparison": create_comparison_page,
    "settings": create_settings_page,
}

PAGES = [*PAGE_BUILDERS, "admin"]


def show_page(target):
    return [gr.update(visible=(page == target)) for page in PAGES]


# highlights the active sidebar item (runs in the browser)
ACTIVE_NAV_JS = """
() => {
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    const el = document.querySelector('.nav-%s');
    if (el) { el.classList.add('active'); }
    window.scrollTo({ top: 0, behavior: 'smooth' });
}
"""

DARK_MODE_JS = """
(on) => {
    document.body.classList.toggle('lb-dark', !!on);
    document.body.classList.toggle('dark', !!on);
}
"""

# logout = fresh page load, so every per-session state (chat history,
# signed-in account, dark mode) is cleared
LOGOUT_JS = "() => { window.location.href = window.location.pathname; }"


# =====================================
# APP
# =====================================

gr.set_static_paths(paths=[str(ASSETS_PATH)])
auth.ensure_default_admin()

# Preload the RAG backend (FAISS index + embedding model + Gemini client) in a
# background thread so the first chat message does not pay the loading cost.
import threading as _threading

def _warm_backend():
    try:
        from modules.rag_service import warm_up
        warm_up()
    except Exception as exc:
        print(f"[app] Backend warm-up skipped: {exc}")

_threading.Thread(target=_warm_backend, daemon=True).start()

with gr.Blocks(title=f"{APP_NAME} - Legal AI Assistant", fill_width=True) as demo:

    session = gr.State(None)   # {"username", "name", "role"} once signed in

    # ---------------- LOGIN SCREEN ----------------
    login = create_login_page()

    # ---------------- MAIN APP (hidden until sign-in) ----------------
    with gr.Row(visible=False, elem_classes=["main-layout"]) as app_view:

        with gr.Column(scale=1, min_width=0, elem_classes=["sidebar"]):
            nav_buttons, dark_toggle, logout_btn = create_sidebar()

        with gr.Column(scale=5, min_width=0, elem_classes=["main-content"]):
            navbar = create_navbar()
            page_panels = [build() for build in PAGE_BUILDERS.values()]
            admin_page, admin_refresh_outputs = create_admin_page(session)
            page_panels.append(admin_page)

    # =================================
    # SIGN IN (shared by both gateways)
    # =================================

    login_outputs = [
        session, login["view"], app_view, navbar, nav_buttons["admin"],
        *page_panels, login["alert"], login["user_password"], login["admin_password"],
    ]

    def sign_in(username, password, gateway):
        account, message = auth.authenticate(username, password)

        if account and account["role"] != gateway:
            account, message = None, (
                "This is an admin account. Please use the Admin Login gateway."
                if account["role"] == "admin" else
                "This account does not have admin access. Please use the User Login gateway."
            )

        if not account:
            return (
                None, gr.update(), gr.update(), gr.update(), gr.update(),
                *[gr.update() for _ in PAGES], alert(False, message), "", "",
            )

        user = auth.public(account)
        return (
            user,
            gr.update(visible=False),
            gr.update(visible=True),
            render_navbar(user),
            gr.update(visible=user["role"] == "admin"),
            *show_page("home"),
            "", "", "",
        )

    for gateway, button, username_box, password_box in (
        ("user", login["user_login_btn"], login["user_username"], login["user_password"]),
        ("admin", login["admin_login_btn"], login["admin_username"], login["admin_password"]),
    ):
        gr.on(
            triggers=[button.click, password_box.submit],
            fn=lambda u, p, g=gateway: sign_in(u, p, g),
            inputs=[username_box, password_box],
            outputs=login_outputs,
            show_progress="hidden",
        ).then(fn=None, js=ACTIVE_NAV_JS % "home")

    # =================================
    # USER SIGN-UP (user gateway only)
    # =================================

    def toggle_signup(show):
        return gr.update(visible=not show), gr.update(visible=show), ""

    login["to_signup_btn"].click(
        fn=lambda: toggle_signup(True),
        outputs=[login["signin_box"], login["signup_box"], login["alert"]])
    login["to_signin_btn"].click(
        fn=lambda: toggle_signup(False),
        outputs=[login["signin_box"], login["signup_box"], login["alert"]])

    def sign_up(name, username, password, confirm):
        if password != confirm:
            return gr.update(), gr.update(), alert(False, "Passwords do not match."), gr.update(), "", ""
        ok, message = auth.create_account(username, name, password, role="user")
        if not ok:
            return gr.update(), gr.update(), alert(False, message), gr.update(), "", ""
        return (
            gr.update(visible=True), gr.update(visible=False),
            alert(True, "Account created. Please sign in with your new username and password."),
            auth.normalise(username), "", "",
        )

    login["signup_btn"].click(
        fn=sign_up,
        inputs=[login["su_name"], login["su_username"], login["su_password"], login["su_confirm"]],
        outputs=[login["signin_box"], login["signup_box"], login["alert"],
                 login["user_username"], login["su_password"], login["su_confirm"]],
    )

    # open the admin gateway directly with  /?gateway=admin
    def pick_gateway(request: gr.Request):
        gateway = (request.query_params.get("gateway") or "user").lower() if request else "user"
        return gr.Tabs(selected="admin" if gateway == "admin" else "user")

    demo.load(fn=pick_gateway, inputs=None, outputs=login["tabs"])
    demo.load(fn=None, js="() => { document.body.classList.remove('dark'); }")

    # =================================
    # NAVIGATION
    # =================================

    for page_name, button in nav_buttons.items():
        event = button.click(
            fn=lambda p=page_name: show_page(p),
            outputs=page_panels,
            queue=False,
            show_progress="hidden",
        ).then(fn=None, js=ACTIVE_NAV_JS % page_name)

        if page_name == "admin":
            event.then(fn=admin_overview, inputs=session, outputs=admin_refresh_outputs)

    dark_toggle.change(fn=None, inputs=dark_toggle, js=DARK_MODE_JS)
    logout_btn.click(fn=lambda: None, outputs=session).then(fn=None, js=LOGOUT_JS)


# =====================================
# LAUNCH
# =====================================

if __name__ == "__main__":
    demo.launch(
        theme=THEME,
        css=CSS,
        head=HEAD,
        server_name="127.0.0.1"
    )
