# LEXORA AI – Legal AI Assistant (Gradio UI)

## Run

    python -m venv venv
    venv\Scripts\activate          (Windows)   |   source venv/bin/activate (Mac/Linux)
    pip install -r requirements.txt
    python app.py                  ->  http://127.0.0.1:7860

## Login – two gateways

| Gateway      | URL                                   | Who                                   |
|--------------|---------------------------------------|---------------------------------------|
| User Login   | http://127.0.0.1:7860/                | Normal users (can also create an account) |
| Admin Login  | http://127.0.0.1:7860/?gateway=admin  | Admins only                           |

* A user account can't sign in through the Admin gateway, and an admin account
  can't sign in through the User gateway. Each gets a clear message pointing to the right gateway.
* Admins see an extra **Admin Panel** item in the sidebar. Users never see it, and every
  admin action is checked again on the server.
* **Logout** (bottom of the sidebar, or the icon in the header on phones) reloads the page,
  so chat history and session data are cleared.
* After 5 wrong passwords an account is locked for 5 minutes.

### First admin

On the first run the app creates one admin and prints it in the terminal:

    username: admin
    password: Admin@123

Sign in through the Admin gateway and change it at once under **Admin Panel → Change My Password**.
The Admin Panel shows a warning until you do.
To choose your own first admin, set these before the first run:

    set LEXORA_ADMIN_USERNAME=myadmin          (Windows)  |  export LEXORA_ADMIN_USERNAME=myadmin
    set LEXORA_ADMIN_PASSWORD=MyStrongPass1               |  export LEXORA_ADMIN_PASSWORD=MyStrongPass1

## How to add a new admin

Admins can't sign up from the login page. Only an existing admin can create one:

1. Sign in through the **Admin Login** gateway.
2. Open **Admin Panel** in the sidebar.
3. Under **Add New Account**, fill in Full Name, Username (3–32 characters: letters, numbers, `_` or `.`)
   and a temporary password (8+ characters, with letters and numbers). Enter it twice.
4. Set **Role** to **Admin**. Choose **User** to create a normal user instead.
5. Click **Create Account**. The account appears in **All Accounts** straight away.
6. Give the new admin their username and temporary password privately. They sign in through
   the Admin gateway and change the password under **Change My Password**.

To take access away, pick the account under **All Accounts → Select account to remove**
and click **Remove Account**. You can't remove yourself, and the last admin can never be removed.

### Where accounts are stored

`data/accounts.json`, created automatically. Passwords are never saved as plain text. They are hashed with
PBKDF2-SHA256 and a random salt. Back up this file to keep your accounts, and never commit it
(it is in `.gitignore`). Set `LEXORA_DATA_DIR` to store it somewhere else.

## Project structure

    app.py                 app shell: login ↔ main layout, navigation, sign-in/up, logout
    config/settings.py     app name, courts, categories, years, disclaimer (single source)
    services/auth.py       account store: hashing, roles, lockout, add/remove/change password
    components/
        icons.py           every SVG icon + emblem + CSS icon masks
        sidebar.py         sidebar (brand, menu, admin item, dark mode, logout)
        navbar.py          header with the signed-in user's name and role
        alerts.py          success / error banner
    pages/
        login.py           login screen with User + Admin gateways
        admin.py           Admin Panel
        home.py, summarize.py, chatbot.py, case_search.py,
        analytics.py, comparison.py, settings.py
    styles/main.css        all styling (light + dark + mobile)

## Connecting your backend

Search for these functions and replace the placeholder text with your API calls:
`pages/chatbot.py::send_message`, `pages/summarize.py::analyze_judgment`,
`pages/case_search.py::search_cases`, `pages/comparison.py::compare_judgments`,
`pages/analytics.py::_search_act`.

## UI design system

| Item        | Value                                                                    |
|-------------|--------------------------------------------------------------------------|
| Display font| Cormorant Garamond (600/700, italic for taglines)                        |
| Body font   | Inter 400/500/600                                                        |
| Burgundy    | `#5b1625` (buttons, user bubble, active menu), deep `#430f1b`            |
| Gold        | `#c3a165` / `#9a7430` (emblem, labels)                                   |
| Sidebar     | taupe-brown gradient `#281f1e -> #54453f` + faded courthouse photo       |
| Main panel  | frosted glass, 36px radius                                               |

Note: don't start a CSS class name with `dark` (for example `dark-toggle`). Gradio treats
`.dark` as its own theme class and rewrites those rules. The switch uses `theme-toggle` for this reason.
