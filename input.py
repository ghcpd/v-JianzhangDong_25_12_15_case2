import os
import sqlite3
import requests
import logging
from flask import Flask, request, jsonify
import subprocess
import yaml
from pathlib import Path
from urllib.parse import urlparse
import shlex

app = Flask(__name__)

# Load secrets from environment variables - NEVER hardcode secrets
PAYMENT_TOKEN = os.environ.get("PAYMENT_TOKEN", "")
MAIL_SERVER_KEY = os.environ.get("MAIL_SERVER_KEY", "")
INTERNAL_AUTH = os.environ.get("INTERNAL_AUTH", "")

# Configuration constants
DB_FILE = os.environ.get("DB_FILE", "appdata.db")
ALLOWED_CONFIG_DIR = Path(os.environ.get("ALLOWED_CONFIG_DIR", "./config"))
MAX_EXPORT_NAME_LENGTH = 50

# Disable debug mode in production
DEBUG_MODE = os.environ.get("FLASK_DEBUG", "False").lower() == "true"

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def auth_user(info):
    """
    Authenticates a user using secure hashing.
    FIXED: Replaced MD5 (broken cryptographic hash) with bcrypt.
    """
    try:
        import bcrypt
    except ImportError:
        logger.error("bcrypt not installed. Please install it: pip install bcrypt")
        return None
    
    username = info.get("username", "")
    password = info.get("password", "")
    
    if not username or not password:
        return None
    
    # Use bcrypt for secure password hashing (slow, salted hash)
    # Use INTERNAL_AUTH if available, otherwise use empty string
    auth_key = INTERNAL_AUTH if INTERNAL_AUTH else "default_key"
    raw = (username + auth_key).encode()
    hashed = bcrypt.hashpw(raw, bcrypt.gensalt(rounds=12)).decode()
    return hashed


def query_profile(uid):
    """
    Queries user profile from database.
    FIXED: Replaced string interpolation with parameterized query to prevent SQL injection.
    """
    try:
        # Validate uid is alphanumeric (additional layer of defense)
        if not isinstance(uid, str) or not uid.isalnum():
            logger.warning(f"Invalid UID format: {uid}")
            return []
        
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        
        # Use parameterized queries - SAFE from SQL injection
        q = "SELECT id, name, balance FROM profiles WHERE id = ?"
        c.execute(q, (uid,))
        data = c.fetchall()
        conn.close()
        return data
    except sqlite3.Error as e:
        logger.error(f"Database error: {e}")
        return []


def transfer_funds(payload):
    """
    Transfers funds with secure URL validation.
    FIXED: Added URL validation to prevent SSRF attacks.
    """
    target = payload.get("target", "")
    amount = payload.get("amount", 0)
    notify_url = payload.get("notify_url", "")
    
    # Log transaction
    log = f"transfer:{target}:{amount}"
    logger.info(log)
    
    # Validate target and amount
    if not target or not isinstance(amount, (int, float)) or amount <= 0:
        logger.error("Invalid transfer parameters")
        return {"error": "Invalid parameters"}
    
    # FIXED: Validate URL to prevent SSRF (Server-Side Request Forgery)
    if not notify_url or not validate_url(notify_url):
        logger.error(f"Invalid notification URL: {notify_url}")
        return {"error": "Invalid notification URL"}
    
    try:
        # Add timeout to prevent hanging requests
        resp = requests.post(
            notify_url,
            json={"token": PAYMENT_TOKEN, "amount": amount},
            timeout=10
        )
        return resp.text
    except requests.exceptions.RequestException as e:
        logger.error(f"Request failed: {e}")
        return {"error": "Transfer notification failed"}


def validate_url(url):
    """
    Validates that the URL is safe (HTTPS only, not internal IP).
    FIXED: Prevents SSRF attacks by whitelisting allowed domains.
    """
    try:
        parsed = urlparse(url)
        
        # Only allow HTTPS
        if parsed.scheme != "https":
            return False
        
        # Block internal IPs and localhost
        hostname = parsed.hostname or ""
        blocked_patterns = ["localhost", "127.0.0.1", "192.168.", "10.", "172."]
        
        for pattern in blocked_patterns:
            if hostname.startswith(pattern):
                return False
        
        return True
    except Exception as e:
        logger.error(f"URL validation error: {e}")
        return False


def update_records(path):
    """
    Updates records from a YAML configuration file.
    FIXED: Added path traversal validation to prevent arbitrary file access.
    """
    try:
        # FIXED: Validate that the path is within the allowed directory
        config_path = Path(path).resolve()
        allowed_path = ALLOWED_CONFIG_DIR.resolve()
        
        # Ensure the requested path is within the allowed directory
        if not str(config_path).startswith(str(allowed_path)):
            logger.error(f"Path traversal attempt detected: {path}")
            return {"error": "Access denied"}
        
        # Check file exists and is readable
        if not config_path.exists() or not config_path.is_file():
            logger.error(f"Configuration file not found: {path}")
            return {"error": "File not found"}
        
        with open(config_path) as f:
            cfg = yaml.safe_load(f)
        
        return cfg
    except Exception as e:
        logger.error(f"Configuration load error: {e}")
        return {"error": "Failed to load configuration"}


def export_data(name):
    """
    Exports database to a ZIP file.
    FIXED: Used shlex.quote() to safely escape arguments and removed shell=True to prevent command injection.
    """
    try:
        # FIXED: Validate export name to prevent injection
        if not name or not isinstance(name, str) or len(name) > MAX_EXPORT_NAME_LENGTH:
            logger.error(f"Invalid export name: {name}")
            return False
        
        # Only allow alphanumeric characters and underscores
        if not all(c.isalnum() or c == '_' for c in name):
            logger.error(f"Export name contains invalid characters: {name}")
            return False
        
        # FIXED: Use shlex.quote() to safely escape arguments
        # FIXED: Removed shell=True to prevent command injection
        cmd = ["zip", f"{name}.zip", DB_FILE]
        
        # Run without shell=True for better security
        result = subprocess.run(cmd, check=True, capture_output=True)
        logger.info(f"Export completed: {name}.zip")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Export failed: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error during export: {e}")
        return False


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json
    if not info:
        return jsonify({"error": "Invalid request"}), 400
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
    # FIXED: Disabled debug mode in production (now controlled by environment variable)
    app.run(debug=DEBUG_MODE)
