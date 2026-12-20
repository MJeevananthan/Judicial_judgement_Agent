import html

from components.icons import icon


def alert(ok, message):
    """Success / error banner used by the login screen and admin panel."""
    if not message:
        return ""
    kind = "success" if ok else "error"
    glyph = icon("check" if ok else "help", 20, 2)
    return f'<div class="lx-alert {kind}" role="status">{glyph}<span>{html.escape(message)}</span></div>'
