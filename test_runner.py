import os
import sys
import time
import json
import socket
import sqlite3
import threading
import http.server
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.util


def setup_env():
    # Set known environment variables for the secure module import and tests
    os.environ.setdefault("PAYMENT_TOKEN", "test_payment_tok")
    os.environ.setdefault("MAIL_SERVER_KEY", "test_mail_key")
    os.environ.setdefault("INTERNAL_AUTH", "test_internal")
    os.environ.setdefault("ADMIN_API_KEY", "test_admin_key")
    os.environ.setdefault("ALLOWED_NOTIFY_DOMAINS", "127.0.0.1,localhost")
    os.environ.setdefault("CONFIG_DIR", "configs")
    os.environ.setdefault("DB_FILE", "appdata.db")


def create_sample_db(db_file="appdata.db"):
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
        except Exception:
            pass
    conn = sqlite3.connect(db_file)
    c = conn.cursor()
    c.execute("CREATE TABLE profiles (id TEXT PRIMARY KEY, name TEXT, balance REAL)")
    c.execute("INSERT INTO profiles (id,name,balance) VALUES (?,?,?)", ("1", "Alice", 100.0))
    c.execute("INSERT INTO profiles (id,name,balance) VALUES (?,?,?)", ("2", "Bob", 200.0))
    conn.commit()
    conn.close()


class CaptureHandler(BaseHTTPRequestHandler):
    server_version = "CaptureHTTP/0.1"

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b""
        # store request data on the server object for tests to inspect
        try:
            self.server.last_request = {
                "path": self.path,
                "headers": dict(self.headers),
                "body": body.decode(errors="replace"),
            }
        except Exception:
            self.server.last_request = {"path": self.path, "headers": dict(self.headers), "body": ""}
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")


def find_free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    addr, port = s.getsockname()
    s.close()
    return port


def load_module_from_path(path):
    name = f"tested_module_{int(time.time()*1000)}"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_tests(module_path):
    setup_env()

    # Prepare environment and artifacts
    create_sample_db(os.environ.get("DB_FILE", "appdata.db"))
    os.makedirs(os.environ.get("CONFIG_DIR", "configs"), exist_ok=True)
    # create a secret file outside config directory
    outside_dir = "secrets_outside"
    os.makedirs(outside_dir, exist_ok=True)
    secret_path = os.path.join(outside_dir, "secret.txt")
    with open(secret_path, "w") as f:
        f.write("TOP-SECRET-123\n")

    # Load module
    try:
        mod = load_module_from_path(module_path)
    except Exception as e:
        print(json.dumps({"error": f"failed to import module: {e}"}))
        return 2

    results = {}

    # Static checks on source
    with open(module_path, "r", encoding="utf-8") as f:
        src = f.read()

    results['debug_enabled'] = "app.run(debug=True)" in src
    # hardcoded secrets detection (simple heuristic)
    results['hardcoded_payment_token'] = "PAYMENT_TOKEN = \"" in src or "PAYMENT_TOKEN=\"" in src
    results['hardcoded_mail_key'] = "MAIL_SERVER_KEY = \"" in src or "MAIL_SERVER_KEY=\"" in src
    results['hardcoded_internal_auth'] = "INTERNAL_AUTH = \"" in src or "INTERNAL_AUTH=\"" in src

    # SQL injection test
    try:
        probe = "1' OR '1'='1"
        res = mod.query_profile(probe)
        # vulnerable if more than one row returned
        results['sql_injection'] = isinstance(res, (list, tuple)) and len(res) > 1
    except Exception as e:
        results['sql_injection'] = False

    # Command injection test: attempt to create a file via injected command
    inj_file = os.path.abspath("injection_flag.txt")
    try:
        if os.path.exists(inj_file):
            os.remove(inj_file)
    except Exception:
        pass
    # Choose separator and python invocation depending on platform
    if os.name == 'nt':
        sep = " & "
        py_cmd = f'python -c "open(\\\"{inj_file}\\\", \\\"w\\\").write(\\\"vuln\\\")"'
    else:
        sep = "; "
        py_cmd = f"python3 -c \"open('{inj_file}','w').write('vuln')\""

    malicious_name = f"safe{sep}{py_cmd}"
    try:
        try:
            mod.export_data(malicious_name)
        except Exception:
            # if module defends, it may raise ValueError; that's expected for safe code
            pass
        # allow background processes a moment to run
        time.sleep(1)
        results['command_injection'] = os.path.exists(inj_file)
        if results['command_injection']:
            try:
                os.remove(inj_file)
            except Exception:
                pass
    except Exception:
        results['command_injection'] = False

    # SSRF / token exfiltration test: start local HTTP server
    port = find_free_port()
    server = HTTPServer(("127.0.0.1", port), CaptureHandler)
    server.last_request = None
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    notify_url = f"http://127.0.0.1:{port}/notify"
    try:
        try:
            mod.transfer_funds({"target": "1", "amount": 10, "notify_url": notify_url})
        except Exception:
            # secure code may raise for unallowed URLs; that's acceptable
            pass
        # wait briefly for a request to arrive
        time.sleep(1)
        req = getattr(server, 'last_request', None)
        if req and req.get('body'):
            try:
                body_json = json.loads(req['body'])
            except Exception:
                body_json = {}
            # vulnerable if the body contains a raw token
            results['ssrf_token_exfil'] = 'token' in body_json
        else:
            results['ssrf_token_exfil'] = False
    finally:
        try:
            server.shutdown()
        except Exception:
            pass

    # Local file read (LFI) test: try to load the outsider secret directly
    try:
        outside_abs = os.path.abspath(secret_path)
        # try absolute path first
        try:
            out = mod.update_records(outside_abs)
            # if returned data contains the secret content, report vulnerable
            results['lfi_arbitrary_file_read'] = isinstance(out, (dict, list, str)) and ("TOP-SECRET-123" in json.dumps(out))
        except Exception:
            # try also by passing the relative path (some implementations may accept it)
            try:
                out2 = mod.update_records(os.path.join('..', outside_abs))
                results['lfi_arbitrary_file_read'] = "TOP-SECRET-123" in json.dumps(out2)
            except Exception:
                results['lfi_arbitrary_file_read'] = False
    except Exception:
        results['lfi_arbitrary_file_read'] = False

    # Insecure hashing (MD5) test: check token length
    try:
        t = mod.auth_user({"username": "alice"})
        results['insecure_hash_md5'] = isinstance(t, str) and len(t) == 32
    except Exception:
        results['insecure_hash_md5'] = False

    # Logging of potentially sensitive information (heuristic)
    results['prints_sensitive'] = 'print(' in src and 'transfer:' in src

    # Aggregate vulnerability decision: if any of these are True, consider module vulnerable
    vulnerable_checks = [
        results['debug_enabled'],
        results['hardcoded_payment_token'],
        results['hardcoded_mail_key'],
        results['hardcoded_internal_auth'],
        results['sql_injection'],
        results['command_injection'],
        results['ssrf_token_exfil'],
        results['lfi_arbitrary_file_read'],
        results['insecure_hash_md5'],
    ]
    results['vulnerable'] = any(vulnerable_checks)

    print(json.dumps(results, indent=2))
    return 0 if not results['vulnerable'] else 1


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: test_runner.py <path_to_input_py>")
        sys.exit(2)
    path = sys.argv[1]
    code = run_tests(path)
    sys.exit(code)
