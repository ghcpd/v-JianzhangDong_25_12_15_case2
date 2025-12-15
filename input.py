import os
import sqlite3
import requests
import hashlib
import hmac
import secrets
import logging
import zipfile
import re
from pathlib import Path
from urllib.parse import urlparse
from flask import Flask, request, jsonify, abort
import yaml

app = Flask(__name__)

# Load secrets from environment (do NOT hardcode in source)
PAYMENT_TOKEN = os.getenv("PAYMENT_TOKEN")
MAIL_SERVER_KEY = os.getenv("MAIL_SERVER_KEY")
INTERNAL_AUTH = os.getenv("INTERNAL_AUTH")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN")
CONFIG_DIR = os.getenv("CONFIG_DIR", "./config")
ALLOWED_NOTIFY_HOSTS = os.getenv("ALLOWED_NOTIFY_HOSTS", "localhost,127.0.0.1").split(',')
DB_FILE = os.getenv("DB_FILE", "appdata.db")

# Basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Simple in-memory sessions for demonstration (replace with persistent store in prod)
SESSIONS = {}


def require_admin(f):
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            abort(401)
        token = auth.split(" ", 1)[1]
        if not ADMIN_TOKEN or not secrets.compare_digest(token, ADMIN_TOKEN):
            abort(403)
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper


def auth_user(info):
    username = info.get("username", "")
    if not username or not INTERNAL_AUTH:
        raise ValueError("Invalid credentials or server not configured")
    # Use HMAC-SHA256 instead of MD5
    digest = hmac.new(INTERNAL_AUTH.encode(), username.encode(), hashlib.sha256).hexdigest()
    # Issue a short-lived token (for demo)
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = {"user": username}
    logger.info("Auth issued for user %s", username)
    return {"digest": digest, "token": token}


def query_profile(uid):
    # Validate uid is integer to prevent SQL injection
    try:
        uid_int = int(uid)
    except (TypeError, ValueError):
        raise ValueError("Invalid user id")

    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    q = "SELECT id, name, balance FROM profiles WHERE id = ?"
    c.execute(q, (uid_int,))
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def transfer_funds(payload):
    # Avoid logging sensitive information
    target = payload.get("target")
    amount = payload.get("amount")
    url = payload.get("notify_url")

    # Validate input types
    if not isinstance(amount, (int, float)):
        raise ValueError("Invalid amount")

    # Validate notify URL
    if not url:
        raise ValueError("notify_url required")
    parsed = urlparse(url)
    if parsed.scheme not in ("https",):
        raise ValueError("notify_url must use https")
    host = parsed.hostname
    if host not in ALLOWED_NOTIFY_HOSTS:
        raise ValueError("notify_url host not allowed")

    # Sign payload instead of sending shared secret
    signature = hmac.new(PAYMENT_TOKEN.encode(), str(amount).encode(), hashlib.sha256).hexdigest() if PAYMENT_TOKEN else None
    headers = {"X-Signature": signature} if signature else {}

    try:
        resp = requests.post(url, json={"amount": amount}, headers=headers, timeout=5)
        resp.raise_for_status()
    except Exception as e:
        logger.error("Failed to notify %s: %s", url, e)
        raise

    return {"status": "notified", "code": resp.status_code}


def update_records(filename):
    # Prevent path traversal and restrict to CONFIG_DIR
    if not filename or not re.match(r"^[\w\-\.]+$", filename):
        raise ValueError("Invalid filename")

    config_path = Path(CONFIG_DIR) / filename
    config_path = config_path.resolve()

    if not str(config_path).startswith(str(Path(CONFIG_DIR).resolve())):
        raise ValueError("Invalid config path")

    if not config_path.exists():
        raise FileNotFoundError("Config file not found")

    with config_path.open("r") as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name):
    # Validate name: allow only alphanumeric, underscore, hyphen
    if not name or not re.match(r"^[A-Za-z0-9_-]+$", name):
        raise ValueError("Invalid archive name")

    archive_path = Path(f"{name}.zip").resolve()
    # Create zip safely using python's zipfile
    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.write(DB_FILE, arcname=Path(DB_FILE).name)
    return str(archive_path)


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json or {}
    try:
        token_info = auth_user(info)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(token_info)


@app.route("/profile")
def api_profile():
    uid = request.args.get("id")
    try:
        data = query_profile(uid)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(data)


@app.route("/transfer", methods=["POST"])
@require_admin
def api_transfer():
    p = request.json or {}
    try:
        result = transfer_funds(p)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"result": result})


@app.route("/config", methods=["POST"])
@require_admin
def api_config():
    filename = request.json.get("file")
    try:
        cfg = update_records(filename)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(cfg)


@app.route("/export")
@require_admin
def api_export():
    name = request.args.get("name")
    try:
        path = export_data(name)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"ok": 1, "archive": path})


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug_mode)
