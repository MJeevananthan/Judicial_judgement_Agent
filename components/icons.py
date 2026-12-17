"""
LEXORA AI icon + emblem library
-------------------------------
Single source of truth for every icon in the UI.

* icon()       -> inline <svg> line icon (used inside HTML blocks)
* emblem()     -> gold laurel-wreath + scales logo (sidebar)
* seal()       -> burgundy circular seal with gold scales (header)
* icon_css()   -> CSS that turns the same icons into CSS masks so that
                  Gradio <button> elements can show them via ::before
"""

import math
from urllib.parse import quote

# ---------------------------------------------------------------
# Line-icon path data (24 x 24 grid, stroke based)
# ---------------------------------------------------------------

PATHS = {
    "scales": (
        '<path d="M12 3.2v16.6"/><path d="M8.2 20.6h7.6"/>'
        '<path d="M4.6 6.6h14.8"/><circle cx="12" cy="3.2" r="0.9"/>'
        '<path d="M4.6 6.6 2.6 13.4M4.6 6.6l2 6.8"/>'
        '<path d="M2.2 13.4h4.8c0 1.7-1.1 2.7-2.4 2.7s-2.4-1-2.4-2.7z"/>'
        '<path d="M19.4 6.6l-2 6.8M19.4 6.6l2 6.8"/>'
        '<path d="M17 13.4h4.8c0 1.7-1.1 2.7-2.4 2.7s-2.4-1-2.4-2.7z"/>'
    ),
    "home": (
        '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/>'
        '<path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'
    ),
    "doc": (
        '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
        '<path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>'
    ),
    "chat": (
        '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>'
        '<path d="M8 12h.01"/><path d="M12 12h.01"/><path d="M16 12h.01"/>'
    ),
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "book": (
        '<path d="M12 7v14"/>'
        '<path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>'
    ),
    "compare": (
        '<path d="M8 3 4 7l4 4"/><path d="M4 7h16"/><path d="m16 21 4-4-4-4"/><path d="M20 17H4"/>'
    ),
    "settings": (
        '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/>'
        '<circle cx="12" cy="12" r="3"/>'
    ),
    "bell": '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
    "chevron": '<path d="m6 9 6 6 6-6"/>',
    "paperclip": '<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/>',
    "send": '<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
    "gavel": '<path d="m14.5 12.5-8 8a2.119 2.119 0 1 1-3-3l8-8"/><path d="m16 16 6-6"/><path d="m8 8 6-6"/><path d="m9 7 8 8"/><path d="m21 11-8-8"/>',
    "help": '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>',
    "ticks": '<path d="M18 6 7 17l-5-5"/><path d="m22 10-7.5 7.5L13 16"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
    "upload": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5"/><path d="M12 3v12"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
    "chart": '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "user": '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    "sparkle": '<path d="M9.94 14.34 12 21l2.06-6.66L21 12l-6.94-2.34L12 3l-2.06 6.66L3 12z"/>',
    "court": '<path d="M3 22h18"/><path d="M6 18v-7M10 18v-7M14 18v-7M18 18v-7"/><path d="M12 2 20 7H4z"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "login": '<path d="m10 17 5-5-5-5"/><path d="M15 12H3"/><path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/>',
    "logout": '<path d="m16 17 5-5-5-5"/><path d="M21 12H9"/><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>',
    "shield": (
        '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1'
        'c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>'
        '<path d="m9 12 2 2 4-4"/>'
    ),
    "lock": '<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "user-plus": (
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>'
        '<path d="M19 8v6"/><path d="M22 11h-6"/>'
    ),
    "users": (
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>'
        '<path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>'
    ),
    "key": '<circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6"/><path d="m15.5 7.5 3 3L22 7l-3-3"/>',
    "trash": (
        '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/>'
        '<path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>'
    ),
}

# Which icon belongs to which sidebar button (key = page key in app.py)
NAV_ICONS = {
    "home": "home",
    "summarize": "doc",
    "chatbot": "chat",
    "case_search": "search",
    "analytics": "book",
    "comparison": "compare",
    "settings": "settings",
    "admin": "shield",
}

# Icons attached to individual buttons through CSS classes
BUTTON_ICONS = {
    "chip-concepts": "scales",
    "chip-cases": "doc",
    "chip-procedures": "gavel",
    "chip-faqs": "help",
    "chat-send-button": "send",
    "attach-btn": "paperclip",
    "case-search-button": "search",
    "compare-button": "scales",
    "analyze-button": "sparkle",
    "upload-zone": "upload",
    "analytics-search-button": "search",
    "login-button": "login",
    "admin-login-button": "shield",
    "logout-btn": "logout",
    "create-account-button": "user-plus",
    "remove-account-button": "trash",
    "change-password-button": "key",
}


def icon(name, size=20, stroke=1.7, cls=""):
    """Inline line icon that inherits the current text colour."""
    return (
        f'<svg class="ic {cls}" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f'{PATHS[name]}</svg>'
    )


# ---------------------------------------------------------------
# Emblem: gold laurel wreath around scales of justice
# ---------------------------------------------------------------

def _wreath(cx, cy, radius, leaf_w, leaf_h, step=13):
    leaves = []
    # left branch runs bottom -> top on the left, right branch mirrors it
    angles = list(range(100, 262, step))
    for a in angles:
        for side in (-1, 1):
            for off, tilt in ((-2.4, 28), (2.4, -28)):
                ang = math.radians(a)
                r = radius + off
                x = cx + side * r * math.cos(ang)
                y = cy + r * math.sin(ang)
                rot = (a if side == 1 else 180 - a) + tilt * side
                leaves.append(
                    f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{leaf_w}" ry="{leaf_h}" '
                    f'transform="rotate({rot:.1f} {x:.1f} {y:.1f})" fill="url(#lbGold)"/>'
                )
    stem = (
        f'<path d="M{cx} {cy+radius+1} A{radius} {radius} 0 0 1 {cx-radius*0.97:.1f} {cy-radius*0.25:.1f}" '
        f'fill="none" stroke="url(#lbGold)" stroke-width="1.4"/>'
        f'<path d="M{cx} {cy+radius+1} A{radius} {radius} 0 0 0 {cx+radius*0.97:.1f} {cy-radius*0.25:.1f}" '
        f'fill="none" stroke="url(#lbGold)" stroke-width="1.4"/>'
    )
    return stem + "".join(leaves)


_GOLD_DEFS = (
    '<defs><linearGradient id="lbGold" gradientUnits="userSpaceOnUse" x1="14" y1="8" x2="106" y2="112">'
    '<stop offset="0" stop-color="#f0d9a0"/><stop offset=".5" stop-color="#c9a45c"/>'
    '<stop offset="1" stop-color="#9a7430"/></linearGradient></defs>'
)

_SCALES_BIG = (
    '<g fill="none" stroke="url(#lbGold)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="60" cy="30" r="3.4" fill="url(#lbGold)"/>'
    '<path d="M60 33.5V84"/>'
    '<path d="M50 92h20"/><path d="M53 92c0-5 3-8 7-8s7 3 7 8"/>'
    '<path d="M33 41c9-3.5 18-4.5 27-4.5s18 1 27 4.5"/>'
    '<path d="M33 41 24 66M33 41l9 25"/><path d="M87 41 78 66M87 41l9 25"/>'
    '<path d="M22 66h22c0 8-5 12-11 12s-11-4-11-12z" fill="url(#lbGold)" fill-opacity=".35"/>'
    '<path d="M76 66h22c0 8-5 12-11 12s-11-4-11-12z" fill="url(#lbGold)" fill-opacity=".35"/>'
    '</g>'
)


def emblem(size=104):
    """Large gold laurel + scales logo for the dark sidebar."""
    svg = (
        f'<svg class="emblem" width="{size}" height="{size}" viewBox="0 0 120 120" role="img" aria-label="LEXORA AI">'
        f'{_GOLD_DEFS}{_wreath(60, 62, 50, 3.4, 8.2)}{_SCALES_BIG}</svg>'
    )
    return svg.replace("lbGold", "lbGoldEmblem")


def seal(size=64):
    """Burgundy circular seal with a gold ring, used in the header."""
    svg = (
        f'<svg class="seal" width="{size}" height="{size}" viewBox="0 0 120 120" role="img" aria-label="LEXORA AI">'
        f'{_GOLD_DEFS}'
        '<defs><radialGradient id="lbWine" cx=".4" cy=".3" r=".9">'
        '<stop offset="0" stop-color="#7b2434"/><stop offset="1" stop-color="#3f0e1a"/></radialGradient></defs>'
        '<circle cx="60" cy="60" r="58" fill="url(#lbWine)"/>'
        '<circle cx="60" cy="60" r="55" fill="none" stroke="url(#lbGold)" stroke-width="2.4"/>'
        f'<g transform="translate(60 60) scale(.8) translate(-60 -60)">{_wreath(60, 60, 46, 3, 7.4, 15)}</g>'
        f'<g transform="translate(60 61) scale(.62) translate(-60 -61)">{_SCALES_BIG}</g>'
        '</svg>'
    )
    return svg.replace("lbGold", "lbGoldSeal").replace("lbWine", "lbWineSeal")


# ---------------------------------------------------------------
# CSS masks (so Gradio buttons can show the same icons)
# ---------------------------------------------------------------

def _mask_uri(name, stroke=1.7):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="black" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">'
        f'{PATHS[name]}</svg>'
    )
    return f'url("data:image/svg+xml,{quote(svg)}")'


def icon_css():
    css = ["/* ---- generated by components/icons.py ---- */"]
    for key, name in NAV_ICONS.items():
        css.append(f".nav-{key}{{--ic:{_mask_uri(name)};}}")
    for cls, name in BUTTON_ICONS.items():
        css.append(f".{cls}{{--ic:{_mask_uri(name, 1.9)};}}")
    css.append(f".theme-toggle{{--ic:{_mask_uri('sun', 1.7)};}}")
    return "\n".join(css) + "\n"
