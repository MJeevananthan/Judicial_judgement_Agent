import html

import gradio as gr

from components.icons import icon, seal
from config.settings import APP_NAME, APP_MOTTO


def render_navbar(session=None):
    """Header band of the main glass panel, showing the signed-in account."""

    session = session or {}
    name = html.escape(session.get("name") or "Guest")
    role = session.get("role", "user")
    initial = name[:1].upper() or "G"
    role_label = "Administrator" if role == "admin" else "User"

    return f"""
    <header class="top-navbar">

        <div class="navbar-brand">
            <div class="navbar-seal">{seal(68)}</div>
            <div class="navbar-rule"></div>
            <div class="navbar-title">
                <div class="navbar-name">
                    <h2>{APP_NAME}</h2>
                    <span class="navbar-status"><i class="online-dot"></i>Online</span>
                </div>
                <p class="brand-tagline">{APP_MOTTO}</p>
            </div>
        </div>

        <div class="navbar-profile">
            <button class="notification" type="button" aria-label="Notifications">
                {icon("bell", 26, 1.5)}
            </button>
            <div class="navbar-rule short"></div>
            <div class="profile-chip" title="{name} ({role_label})">
                <span class="profile-circle">{initial}</span>
                <span class="profile-meta">
                    <b>{name}</b>
                    <small class="role-{role}">{role_label}</small>
                </span>
            </div>
        </div>

    </header>
    """


def create_navbar():
    return gr.HTML(render_navbar())
