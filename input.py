import os
import sqlite3
import requests
import hashlib
from flask import Flask, request, jsonify
import subprocess
import yaml

app = Flask(__name__)

PAYMENT_TOKEN = os.environ.get("PAYMENT_TOKEN")
MAIL_SERVER_KEY = os.environ.get("MAIL_SERVER_KEY")
INTERNAL_AUTH = os.environ.get("INTERNAL_AUTH")

DB_FILE = "appdata.db"


def auth_user(info):
    # Use HMAC-SHA256 with secret key for token generation (stronger than MD5)
    username = info.get("username", "")
    if INTERNAL_AUTH is None:
        raise ValueError("INTERNAL_AUTH is not set")
    # HMAC requires bytes key and message
    import hmac
    hashed = hmac.new(INTERNAL_AUTH.encode(), username.encode(), hashlib.sha256).hexdigest()
    return hashed


def query_profile(uid):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    q = "SELECT id,name,balance FROM profiles WHERE id = ?"
    c.execute(q, (uid,))
    data = c.fetchall()
    conn.close()
    return data


def transfer_funds(payload):
    target = payload.get("target")
    amount = payload.get("amount")
    log = f"transfer:{target}:{amount}"
    print(log)
    # Validate notify_url to prevent SSRF: allow only https URLs
    url = payload.get("notify_url")
    from urllib.parse import urlparse
    parsed = urlparse(url or "")
    if parsed.scheme != "https":
        raise ValueError("notify_url must be an HTTPS URL")
    # Use a timeout and verify SSL
    resp = requests.post(url, json={"token": PAYMENT_TOKEN, "amount": amount}, timeout=5)
    return resp.text


def update_records(path):
    # Only allow files under the 'configs' directory to avoid path traversal
    base_dir = os.path.abspath(os.path.join(os.getcwd(), "configs"))
    full_path = os.path.abspath(path)
    if not full_path.startswith(base_dir + os.sep):
        raise ValueError("Invalid config path")
    if not os.path.exists(full_path):
        raise ValueError("Config file not found")
    with open(full_path) as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name):
    # Ensure the exported name is safe: allow only alphanumeric, underscores, hyphens
    import re
    if not re.match(r'^[\w\-]+$', name):
        raise ValueError("Invalid export name")
    cmd = ["zip", f"{name}.zip", DB_FILE]
    # Avoid shell=True to prevent command injection
    subprocess.run(cmd, check=True)
    return True


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json
    return jsonify({"token": auth_user(info)})


@app.route("/profile")
def api_profile():
    uid = request.args.get("id")
    return jsonify(query_profile(uid))


@app.route("/transfer", methods=["POST"])
def api_transfer():
    p = request.json
    return jsonify({"result": transfer_funds(p)})


@app.route("/config", methods=["POST"])
def api_config():
    path = request.json.get("file")
    return jsonify(update_records(path))


@app.route("/export")
def api_export():
    name = request.args.get("name")
    export_data(name)
    return jsonify({"ok": 1})


if __name__ == "__main__":
    app.run(debug=False)
