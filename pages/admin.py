"""
Admin Panel (visible only to admins)
------------------------------------
* Add a new Admin or User account
* See every account, remove an account
* Change your own password

Every handler re-checks the role on the server (services.auth.is_admin),
so hiding the menu button is not the only protection.
"""

import gradio as gr

from components.alerts import alert
from components.icons import icon
from services import auth


TABLE_HEADERS = ["Username", "Full Name", "Role", "Created On", "Created By", "Last Login"]

NOT_ALLOWED = "Only signed-in admins can do this."

HOW_TO_HTML = f"""
<div class="settings-card how-to-card">
    <div class="how-to-head">
        <span class="ico-chip">{icon("user-plus", 24, 1.6)}</span>
        <div>
            <h3>How to add a new admin</h3>
            <p>Admins cannot sign up from the login page. Only an existing admin can create one.</p>
        </div>
    </div>
    <ol class="how-to-steps">
        <li><b>Fill the form</b> under <i>Add New Account</i>: full name, a username
            (3-32 letters, numbers, <code>_</code> or <code>.</code>) and a temporary password
            (8+ characters with letters and numbers).</li>
        <li><b>Choose the role "Admin"</b>. Choose "User" to create a normal user instead.</li>
        <li><b>Click Create Account.</b> The new account appears in <i>All Accounts</i> straight away.</li>
        <li><b>Share the username and temporary password</b> with the new admin privately.
            They sign in through the <i>Admin Login</i> gateway and should change the password
            from <i>Change My Password</i>.</li>
    </ol>
    <p class="how-to-foot">To take access away, pick the account under <i>All Accounts</i> and click
    <b>Remove Account</b>. You cannot remove yourself, and the last admin can never be removed.</p>
</div>
"""


def _stat(icon_name, value, label):
    return f"""
    <div class="stat-card">
        <div class="ico-chip">{icon(icon_name, 26, 1.6)}</div>
        <h2>{value}</h2>
        <p>{label}</p>
    </div>
    """


def render_stats(accounts):
    admins = sum(a["role"] == "admin" for a in accounts)
    return (
        '<div class="admin-stats">'
        + _stat("users", len(accounts), "Total Accounts")
        + _stat("shield", admins, "Administrators")
        + _stat("user", len(accounts) - admins, "Users")
        + "</div>"
    )


def _table_rows(accounts):
    return [
        [a["username"], a["name"], a["role"].title(), a["created_at"],
         a["created_by"], a["last_login"] or "Never"]
        for a in accounts
    ]


def admin_overview(session):
    """Refreshes warning banner, stats, table and the remove dropdown."""
    if not auth.is_admin(session):
        return "", render_stats([]), [], gr.update(choices=[], value=None)

    accounts = auth.list_accounts()
    me = auth.get_account(session["username"])
    warning = alert(
        False,
        "You are still using the default admin password. Change it below under Change My Password."
    ) if me.get("default_password") else ""
    choices = [a["username"] for a in accounts if a["username"] != me["username"]]

    return (
        warning,
        render_stats(accounts),
        _table_rows(accounts),
        gr.update(choices=choices, value=None),
    )


def create_admin_page(session):
    """Returns (page, refresh_outputs) - call admin_overview into refresh_outputs."""

    with gr.Column(
        visible=False,
        elem_classes=["content-panel", "admin-page"]
    ) as page:

        gr.HTML("""
        <div class="settings-header">
            <span class="section-label">Administration</span>
            <h1 class="page-title">Admin Panel</h1>
            <p class="page-description">
                Manage who can access LEXORA AI: add admins and users,
                review accounts and keep your own password safe.
            </p>
        </div>
        """)

        warning = gr.HTML("")
        stats = gr.HTML(render_stats([]))
        gr.HTML(HOW_TO_HTML)

        with gr.Row(elem_classes=["admin-forms"], equal_height=False):

            # ADD ACCOUNT
            with gr.Column(elem_classes=["settings-card"]):
                gr.HTML("""
                <h3>Add New Account</h3>
                <p>Create an admin or a user account.</p>
                """)
                new_name = gr.Textbox(label="Full Name", placeholder="e.g. Priya Raman")
                new_username = gr.Textbox(label="Username", placeholder="e.g. priya.admin")
                new_password = gr.Textbox(label="Temporary Password", type="password",
                                          placeholder="Min. 8 chars, letters + numbers")
                new_confirm = gr.Textbox(label="Confirm Password", type="password",
                                         placeholder="Re-enter password")
                new_role = gr.Radio(choices=["Admin", "User"], value="Admin", label="Role")
                create_btn = gr.Button("Create Account",
                                       elem_classes=["save-settings-button", "create-account-button"])
                create_status = gr.HTML("")

            # CHANGE MY PASSWORD
            with gr.Column(elem_classes=["settings-card"]):
                gr.HTML("""
                <h3>Change My Password</h3>
                <p>Update the password of the admin account you are signed in with.</p>
                """)
                cur_password = gr.Textbox(label="Current Password", type="password")
                next_password = gr.Textbox(label="New Password", type="password",
                                           placeholder="Min. 8 chars, letters + numbers")
                next_confirm = gr.Textbox(label="Confirm New Password", type="password")
                password_btn = gr.Button("Update Password",
                                         elem_classes=["save-settings-button", "change-password-button"])
                password_status = gr.HTML("")

        # ACCOUNT LIST
        with gr.Column(elem_classes=["settings-card"]):
            gr.HTML("""
            <h3>All Accounts</h3>
            <p>Everyone who can sign in to LEXORA AI.</p>
            """)
            table = gr.Dataframe(
                headers=TABLE_HEADERS,
                datatype=["str"] * len(TABLE_HEADERS),
                value=[],
                interactive=False,
                show_label=False,
            )
            with gr.Row(elem_classes=["remove-row"]):
                remove_select = gr.Dropdown(choices=[], label="Select account to remove")
                remove_btn = gr.Button("Remove Account", elem_classes=["remove-account-button"])
            remove_status = gr.HTML("")

    refresh_outputs = [warning, stats, table, remove_select]

    # -----------------------------------------------------------------
    # EVENTS
    # -----------------------------------------------------------------

    def create_account(session, name, username, password, confirm, role):
        if not auth.is_admin(session):
            return alert(False, NOT_ALLOWED), name, username, "", ""
        if password != confirm:
            return alert(False, "Passwords do not match."), name, username, "", ""
        ok, message = auth.create_account(
            username, name, password, role.lower(), created_by=session["username"])
        if ok:
            return alert(True, message), "", "", "", ""
        return alert(False, message), name, username, "", ""

    def change_password(session, current, new, confirm):
        if not auth.is_admin(session):
            return alert(False, NOT_ALLOWED), "", "", ""
        ok, message = auth.change_password(session["username"], current, new, confirm)
        return alert(ok, message), "", "", ""

    def remove_account(session, username):
        if not auth.is_admin(session):
            return alert(False, NOT_ALLOWED)
        ok, message = auth.remove_account(username, session["username"])
        return alert(ok, message)

    create_btn.click(
        fn=create_account,
        inputs=[session, new_name, new_username, new_password, new_confirm, new_role],
        outputs=[create_status, new_name, new_username, new_password, new_confirm],
    ).then(fn=admin_overview, inputs=session, outputs=refresh_outputs)

    password_btn.click(
        fn=change_password,
        inputs=[session, cur_password, next_password, next_confirm],
        outputs=[password_status, cur_password, next_password, next_confirm],
    ).then(fn=admin_overview, inputs=session, outputs=refresh_outputs)

    remove_btn.click(
        fn=remove_account,
        inputs=[session, remove_select],
        outputs=remove_status,
    ).then(fn=admin_overview, inputs=session, outputs=refresh_outputs)

    return page, refresh_outputs
