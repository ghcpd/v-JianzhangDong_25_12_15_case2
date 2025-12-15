import os
import sqlite3
import requests
import hashlib
import hmac
import logging
from flask import Flask, request, jsonify
import subprocess
import yaml
import zipfile
import re
from urllib.parse import urlparse

app = Flask(__name__)

PAYMENT_TOKEN = os.getenv("PAYMENT_TOKEN")
MAIL_SERVER_KEY = os.getenv("MAIL_SERVER_KEY")
INTERNAL_AUTH = os.getenv("INTERNAL_AUTH")
# Optional comma-separated list of allowed domains for notify URLs (e.g. "example.com,api.example.com")
API_ALLOWED_DOMAINS = os.getenv("API_ALLOWED_DOMAINS", "")
ALLOWED_DOMAINS = [d.strip() for d in API_ALLOWED_DOMAINS.split(",") if d.strip()]

DB_FILE = os.getenv("DB_FILE", "appdata.db")

# Basic logging configuration
logging.basicConfig(level=logging.INFO)
API_KEY = os.getenv("API_KEY")


def auth_user(info: dict) -> str:
    username = info.get("username", "")
    if not INTERNAL_AUTH:
        raise RuntimeError("Server configuration error: missing INTERNAL_AUTH")
    # Use HMAC-SHA256 instead of MD5
    token = hmac.new(INTERNAL_AUTH.encode(), msg=username.encode(), digestmod=hashlib.sha256).hexdigest()
    return token


def query_profile(uid):
    # Validate user id as integer
    try:
        uid_int = int(uid)
    except (TypeError, ValueError):
        raise ValueError("Invalid user id")
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    q = "SELECT id,name,balance FROM profiles WHERE id = ?"
    c.execute(q, (uid_int,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def transfer_funds(payload):
    target = payload.get("target")
    amount = payload.get("amount")
    url = payload.get("notify_url")
    # Basic validation
    if not target or amount is None:
        raise ValueError("target and amount required")
    try:
        amount = float(amount)
        if amount <= 0:
            raise ValueError("amount must be positive")
    except (TypeError, ValueError):
        raise ValueError("invalid amount")
    # Validate notify URL against allow-list if configured
    if url:
        parsed = urlparse(url)
        if parsed.scheme not in ("https", "http"):
            raise ValueError("invalid notify_url")
        hostname = parsed.hostname or ""
        if ALLOWED_DOMAINS and hostname not in ALLOWED_DOMAINS:
            raise ValueError("notify_url domain not allowed")
        try:
            resp = requests.post(url, json={"token": PAYMENT_TOKEN, "amount": amount}, timeout=5)
            return {"status_code": resp.status_code, "ok": resp.ok}
        except requests.RequestException as e:
            logging.exception("Failed to send notification")
            return {"error": str(e)}
    else:
        logging.info("No notify_url provided")
        return {"status": "no_notify"}


def update_records(filename):
    # Only allow reading YAML files from ./configs
    if not filename or '..' in filename or filename.startswith('/'):
        raise ValueError("invalid filename")
    if not re.match(r'^[A-Za-z0-9_.-]+\\.ya?ml$', filename):
        raise ValueError("filename must be a yaml file")
    base_dir = os.path.join(os.path.dirname(__file__), 'configs')
    os.makedirs(base_dir, exist_ok=True)
    safe_path = os.path.join(base_dir, filename)
    if not os.path.isfile(safe_path):
        raise FileNotFoundError("config file not found")
    with open(safe_path, 'r') as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name):
    # allow only safe filenames
    if not name or not re.match(r'^[A-Za-z0-9_-]+$', name):
        raise ValueError("invalid export name")
    zip_name = f"{name}.zip"
    with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zf:
        if not os.path.isfile(DB_FILE):
            raise FileNotFoundError("database file missing")
        zf.write(DB_FILE, arcname=os.path.basename(DB_FILE))
    return zip_name


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json
    return jsonify({"token": auth_user(info)})


def require_api_key(func):
    from functools import wraps
    @wraps(func)
    def wrapper(*args, **kwargs):
        key = request.headers.get("X-API-Key")
        if not API_KEY or key != API_KEY:
            return jsonify({"error": "unauthorized"}), 401
        return func(*args, **kwargs)
    return wrapper


@app.route("/profile")
@require_api_key
def api_profile():
    uid = request.args.get("id")
    try:
        return jsonify(query_profile(uid))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/transfer", methods=["POST"])
@require_api_key
def api_transfer():
    p = request.json or {}
    try:
        return jsonify({"result": transfer_funds(p)})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/config", methods=["POST"])
@require_api_key
def api_config():
    filename = (request.json or {}).get("file")
    try:
        return jsonify(update_records(filename))
    except (ValueError, FileNotFoundError) as e:
        return jsonify({"error": str(e)}), 400


@app.route("/export")
@require_api_key
def api_export():
    name = request.args.get("name")
    try:
        zip_name = export_data(name)
        return jsonify({"ok": 1, "file": zip_name})
    except (ValueError, FileNotFoundError) as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "False").lower() == "true")
