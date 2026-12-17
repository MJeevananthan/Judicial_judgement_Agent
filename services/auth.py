"""
Account store for LEXORA AI
---------------------------
* Two roles: "user" and "admin".
* Passwords are never stored in plain text: PBKDF2-SHA256 + random salt.
* Accounts live in  data/accounts.json  (created automatically).
* On the very first run one admin account is created:
      username  -> env LEXORA_ADMIN_USERNAME   (default: admin)
      password  -> env LEXORA_ADMIN_PASSWORD   (default: Admin@123)
  Change that password from Admin Panel -> Change My Password.
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("LEXORA_DATA_DIR", BASE_DIR / "data"))
ACCOUNTS_FILE = DATA_DIR / "accounts.json"

ROLES = ("user", "admin")
DEFAULT_ADMIN_USERNAME = os.environ.get("LEXORA_ADMIN_USERNAME", "admin")
DEFAULT_ADMIN_PASSWORD = os.environ.get("LEXORA_ADMIN_PASSWORD", "Admin@123")

ITERATIONS = 200_000
MAX_FAILED_ATTEMPTS = 5
LOCK_SECONDS = 5 * 60

USERNAME_RE = re.compile(r"^[a-z0-9_.]{3,32}$")

_lock = threading.Lock()
_failures = {}   # username -> (count, locked_until)


# ---------------------------------------------------------------
# helpers
# ---------------------------------------------------------------

def _now():
    return datetime.now().strftime("%d %b %Y, %I:%M %p")


def _hash(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), ITERATIONS
    ).hex()


def _load():
    if not ACCOUNTS_FILE.exists():
        return {}
    return json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))


def _save(accounts):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = ACCOUNTS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(accounts, indent=2), encoding="utf-8")
    os.replace(tmp, ACCOUNTS_FILE)   # atomic write


def normalise(username):
    return (username or "").strip().lower()


def validate_username(username):
    if not USERNAME_RE.match(username):
        return "Username must be 3-32 characters: letters, numbers, '_' or '.'."
    return None


def validate_password(password, confirm=None):
    if len(password or "") < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must contain at least one letter and one number."
    if confirm is not None and password != confirm:
        return "Passwords do not match."
    return None


def public(account):
    """Session-safe view of an account (no hash / salt)."""
    return {
        "username": account["username"],
        "name": account["name"],
        "role": account["role"],
    }


# ---------------------------------------------------------------
# public API
# ---------------------------------------------------------------

def ensure_default_admin():
    """Create the first admin if the store has no admin yet."""
    with _lock:
        accounts = _load()
        if any(a["role"] == "admin" for a in accounts.values()):
            return False
        username = normalise(DEFAULT_ADMIN_USERNAME)
        salt = secrets.token_hex(16)
        accounts[username] = {
            "username": username,
            "name": "System Administrator",
            "role": "admin",
            "salt": salt,
            "password_hash": _hash(DEFAULT_ADMIN_PASSWORD, salt),
            "created_at": _now(),
            "created_by": "system",
            "last_login": "",
            "default_password": True,
        }
        _save(accounts)
    print(
        f"\n[LEXORA AI] First admin created -> username: '{username}'  "
        f"password: '{DEFAULT_ADMIN_PASSWORD}'\n"
        "[LEXORA AI] Sign in through the Admin Login gateway and change this "
        "password from Admin Panel -> Change My Password.\n"
    )
    return True


def create_account(username, name, password, role="user", created_by="self-registration"):
    """Returns (ok, message)."""
    username = normalise(username)
    name = (name or "").strip()

    if role not in ROLES:
        return False, "Invalid role."
    if not name:
        return False, "Full name is required."
    error = validate_username(username) or validate_password(password)
    if error:
        return False, error

    with _lock:
        accounts = _load()
        if username in accounts:
            return False, f"Username '{username}' is already taken."
        salt = secrets.token_hex(16)
        accounts[username] = {
            "username": username,
            "name": name,
            "role": role,
            "salt": salt,
            "password_hash": _hash(password, salt),
            "created_at": _now(),
            "created_by": created_by,
            "last_login": "",
            "default_password": False,
        }
        _save(accounts)

    return True, f"{role.title()} account '{username}' created successfully."


def authenticate(username, password):
    """Returns (account | None, message)."""
    username = normalise(username)
    if not username or not password:
        return None, "Please enter your username and password."

    count, locked_until = _failures.get(username, (0, 0))
    if locked_until > time.time():
        minutes = int((locked_until - time.time()) // 60) + 1
        return None, f"Too many failed attempts. Try again in {minutes} minute(s)."

    with _lock:
        accounts = _load()
        account = accounts.get(username)
        valid = account is not None and hmac.compare_digest(
            _hash(password, account["salt"]), account["password_hash"]
        )
        if valid:
            account["last_login"] = _now()
            _save(accounts)

    if not valid:
        count += 1
        _failures[username] = (
            (0, time.time() + LOCK_SECONDS) if count >= MAX_FAILED_ATTEMPTS
            else (count, 0)
        )
        return None, "Invalid username or password."

    _failures.pop(username, None)
    return account, "Signed in."


def get_account(username):
    return _load().get(normalise(username))


def is_admin(session):
    """Server-side role check (re-reads the store, so removed admins lose access)."""
    if not session:
        return False
    account = get_account(session.get("username"))
    return bool(account and account["role"] == "admin")


def list_accounts():
    return sorted(_load().values(), key=lambda a: (a["role"] != "admin", a["username"]))


def remove_account(username, acting_admin):
    username = normalise(username)
    if not username:
        return False, "Select an account to remove."
    if username == normalise(acting_admin):
        return False, "You cannot remove your own account while signed in."

    with _lock:
        accounts = _load()
        account = accounts.get(username)
        if not account:
            return False, f"Account '{username}' was not found."
        admins = [a for a in accounts.values() if a["role"] == "admin"]
        if account["role"] == "admin" and len(admins) <= 1:
            return False, "At least one admin account must remain."
        del accounts[username]
        _save(accounts)

    return True, f"Account '{username}' removed."


def change_password(username, current, new, confirm):
    username = normalise(username)
    error = validate_password(new, confirm)
    if error:
        return False, error

    with _lock:
        accounts = _load()
        account = accounts.get(username)
        if not account or not hmac.compare_digest(
            _hash(current or "", account["salt"]), account["password_hash"]
        ):
            return False, "Current password is incorrect."
        if current == new:
            return False, "New password must be different from the current one."
        account["salt"] = secrets.token_hex(16)
        account["password_hash"] = _hash(new, account["salt"])
        account["default_password"] = False
        _save(accounts)

    return True, "Password updated successfully."
