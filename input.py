import os
import re
import sqlite3
import requests
import hashlib
import hmac
import logging
import zipfile
import yaml
import ipaddress
from urllib.parse import urlparse
from flask import Flask, request, jsonify
from functools import wraps

app = Flask(__name__)

# Load secrets and configuration from environment (do NOT hardcode secrets in source)
PAYMENT_TOKEN = os.environ.get("PAYMENT_TOKEN")
MAIL_SERVER_KEY = os.environ.get("MAIL_SERVER_KEY")
INTERNAL_AUTH = os.environ.get("INTERNAL_AUTH")
ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY")

DB_FILE = os.environ.get("DB_FILE", "appdata.db")
CONFIG_DIR = os.environ.get("CONFIG_DIR", "configs")
# Comma separated allowed notify domains (e.g. "example.com,api.example.com,127.0.0.1")
ALLOWED_NOTIFY_DOMAINS = os.environ.get("ALLOWED_NOTIFY_DOMAINS", "")

# Basic runtime checks to avoid insecure defaults
missing = [n for n, v in (
    ("PAYMENT_TOKEN", PAYMENT_TOKEN),
    ("MAIL_SERVER_KEY", MAIL_SERVER_KEY),
    ("INTERNAL_AUTH", INTERNAL_AUTH),
    ("ADMIN_API_KEY", ADMIN_API_KEY),
) if not v]
if missing:
    raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")

os.makedirs(CONFIG_DIR, exist_ok=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _is_ip_private(hostname):
    try:
        ip = ipaddress.ip_address(hostname)
        return ip.is_private or ip.is_loopback
    except Exception:
        return False


def _host_allowed(hostname):
    if not ALLOWED_NOTIFY_DOMAINS:
        return False
    allowed = [h.strip().lower() for h in ALLOWED_NOTIFY_DOMAINS.split(",") if h.strip()]
    hn = hostname.lower()
    for a in allowed:
        if hn == a or hn.endswith("." + a):
            return True
    # allow local loopback explicitly if configured
    if hn in ("127.0.0.1", "localhost", "::1") and ("127.0.0.1" in allowed or "localhost" in allowed):
        return True
    return False


def is_allowed_notify_url(url):
    try:
        p = urlparse(url)
        if p.scheme not in ("http", "https"):
            return False
        host = p.hostname
        if not host:
            return False
        # If allowed domains set, enforce them
        if ALLOWED_NOTIFY_DOMAINS:
            if not _host_allowed(host):
                return False
        # Disallow private IPs unless explicitly allowed
        try:
            # If hostname is an IP address and private, reject unless explicitly allowed
            ipaddress.ip_address(host)
            if _is_ip_private(host) and not _host_allowed(host):
                return False
        except Exception:
            # hostname is not an IP, that's fine
            pass
        return True
    except Exception:
        return False


def require_api_key(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        key = request.headers.get("X-API-KEY")
        if key != ADMIN_API_KEY:
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)

    return wrapper


def auth_user(info):
    """Generate a HMAC-SHA256 token for a username using INTERNAL_AUTH as the key."""
    username = (info or {}).get("username", "")
    if not username:
        raise ValueError("username required")
    dig = hmac.new(INTERNAL_AUTH.encode(), username.encode(), hashlib.sha256).hexdigest()
    return dig


def query_profile(uid):
    """Safe parameterized SQL query to avoid injection."""
    conn = sqlite3.connect(DB_FILE)
    try:
        c = conn.cursor()
        # Use parameterized queries to avoid SQL injection
        c.execute("SELECT id,name,balance FROM profiles WHERE id = ?", (uid,))
        data = c.fetchall()
        return data
    finally:
        conn.close()


def transfer_funds(payload):
    """Perform a funds transfer and optionally notify an allowed endpoint.

    This function validates inputs, avoids leaking raw secrets, and signs
    the notification payload instead of sending the raw PAYMENT_TOKEN.
    """
    target = payload.get("target")
    amount = payload.get("amount")
    if target is None or amount is None:
        raise ValueError("target and amount are required")

    logger.info("transfer:%s:%s", target, amount)

    url = payload.get("notify_url")
    if not url:
        return "no-notify"

    if not is_allowed_notify_url(url):
        raise ValueError("notify_url is not allowed")

    # Sign the notification instead of sending the raw token
    signature = hmac.new(PAYMENT_TOKEN.encode(), str(amount).encode(), hashlib.sha256).hexdigest()
    headers = {"X-Signature": signature}
    body = {"amount": amount}
    try:
        resp = requests.post(url, json=body, headers=headers, timeout=5)
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as e:
        logger.exception("notify failed: %s", e)
        return str(e)


def update_records(path):
    """Load YAML config from a configured safe directory only."""
    # Only allow filenames (no path separators) and load from CONFIG_DIR
    if os.path.isabs(path) or ".." in path or os.path.sep in path:
        raise ValueError("invalid config path")
    safe_path = os.path.join(CONFIG_DIR, path)
    safe_abs = os.path.abspath(safe_path)
    cfg_dir_abs = os.path.abspath(CONFIG_DIR)
    if not safe_abs.startswith(cfg_dir_abs + os.path.sep) and safe_abs != cfg_dir_abs:
        raise ValueError("invalid config path")
    with open(safe_abs) as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name):
    """Create a zip archive safely without invoking a shell.

    Name is validated to a strict pattern to avoid command injection and path traversal.
    """
    # Only allow safe simple archive names (alphanum, underscore, dash)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name or ""):
        raise ValueError("invalid export name")
    archive_name = f"{name}.zip"
    # Use Python's zipfile module to avoid shells
    with zipfile.ZipFile(archive_name, "w", zipfile.ZIP_DEFLATED) as zf:
        # Add the database file using a safe arcname
        if not os.path.exists(DB_FILE):
            raise FileNotFoundError("database file not found")
        zf.write(DB_FILE, arcname=os.path.basename(DB_FILE))
    return True


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json
    try:
        token = auth_user(info)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"token": token})


@app.route("/profile")
@require_api_key
def api_profile():
    uid = request.args.get("id")
    try:
        data = query_profile(uid)
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/transfer", methods=["POST"])
@require_api_key
def api_transfer():
    p = request.json
    try:
        result = transfer_funds(p)
        return jsonify({"result": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/config", methods=["POST"])
@require_api_key
def api_config():
    path = request.json.get("file")
    try:
        cfg = update_records(path)
        return jsonify(cfg)
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/export")
@require_api_key
def api_export():
    name = request.args.get("name")
    try:
        export_data(name)
        return jsonify({"ok": 1})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    # Never run with debug=True in production
    app.run(host="0.0.0.0", debug=False)
