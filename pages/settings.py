import gradio as gr

from config.settings import COURTS, CATEGORIES, YEARS


# (court, category, year, summary length, citations, findings,
#  references, notifications, upload alerts)
DEFAULTS = (
    "All Courts", "All Categories", "All Years", "Balanced",
    True, True, True, True, True,
)


def _on_off(value):
    return "Enabled" if value else "Disabled"


def create_settings_page():

    with gr.Column(
        visible=False,
        elem_classes=["content-panel", "settings-page"]
    ) as page:

        gr.HTML("""
        <div class="settings-header">
            <span class="section-label">Configuration</span>
            <h1 class="page-title">Settings & Preferences</h1>
            <p class="page-description">
                Customize your legal research and document analysis experience.
            </p>
        </div>
        """)

        # COURT PREFERENCES
        with gr.Column(elem_classes=["settings-card"]):
            gr.HTML("""
            <h3>Court Preferences</h3>
            <p>Configure your default legal research preferences.</p>
            """)
            default_court = gr.Dropdown(
                choices=["All Courts", *COURTS], value=DEFAULTS[0], label="Default Court")
            default_category = gr.Dropdown(
                choices=["All Categories", *CATEGORIES], value=DEFAULTS[1], label="Default Case Category")
            default_year = gr.Dropdown(
                choices=["All Years", *YEARS], value=DEFAULTS[2], label="Default Judgment Year")

        # ANALYSIS PREFERENCES
        with gr.Column(elem_classes=["settings-card"]):
            gr.HTML("""
            <h3>Document Analysis Preferences</h3>
            <p>Choose how judgment analysis results should be presented.</p>
            """)
            summary_length = gr.Radio(
                choices=["Concise", "Balanced", "Detailed"], value=DEFAULTS[3], label="Summary Length")
            include_citations = gr.Checkbox(value=DEFAULTS[4], label="Include legal citations")
            include_key_findings = gr.Checkbox(value=DEFAULTS[5], label="Include key legal findings")
            include_references = gr.Checkbox(value=DEFAULTS[6], label="Include page and paragraph references")

        # NOTIFICATIONS
        with gr.Column(elem_classes=["settings-card"]):
            gr.HTML("""
            <h3>Notification Preferences</h3>
            <p>Manage your interface notifications.</p>
            """)
            show_notifications = gr.Checkbox(value=DEFAULTS[7], label="Show analysis completion notifications")
            show_upload_alerts = gr.Checkbox(value=DEFAULTS[8], label="Show document upload alerts")

        save_btn = gr.Button("Save Preferences", elem_classes=["save-settings-button"])
        settings_status = gr.Markdown()
        reset_btn = gr.Button("Reset to Default", elem_classes=["reset-settings-button"])

    fields = [
        default_court, default_category, default_year, summary_length,
        include_citations, include_key_findings, include_references,
        show_notifications, show_upload_alerts,
    ]

    def save_settings(court, category, year, length, citations, findings,
                      references, notifications, alerts):
        return f"""
✓ **Preferences saved successfully.**

- Default Court: {court}
- Case Category: {category}
- Judgment Year: {year}
- Summary Length: {length}
- Legal Citations: {_on_off(citations)}
- Key Findings: {_on_off(findings)}
- References: {_on_off(references)}
- Notifications: {_on_off(notifications)}
- Upload Alerts: {_on_off(alerts)}

<small>Frontend demonstration only. Permanent storage will be added during backend integration.</small>
"""

    save_btn.click(fn=save_settings, inputs=fields, outputs=settings_status)
    reset_btn.click(fn=lambda: (*DEFAULTS, ""), inputs=None, outputs=[*fields, settings_status])

    return page
