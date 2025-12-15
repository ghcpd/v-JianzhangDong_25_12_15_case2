import os
import sys
import importlib
import importlib.machinery
import subprocess
import tempfile
import sqlite3
import json
import types
from unittest import mock

BASE_DIR = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(BASE_DIR, '..'))


def load_module_for_target(target, extra_env=None):
    """Load input.py or input_backup.py as a module based on target.
    target: 'backup' or 'fixed'
    extra_env: dict of environment variables to set before loading
    """
    env = os.environ.copy()
    # Provide sensible defaults for secrets used during tests
    env.setdefault('INTERNAL_AUTH', 'test_internal_secret')
    env.setdefault('API_KEY', 'test_api_key')
    env.setdefault('PAYMENT_TOKEN', 'tok_test')
    if extra_env:
        env.update(extra_env)
    # Import by filename into a new module namespace
    if target == 'backup':
        path = os.path.join(ROOT, 'input_backup.py')
        mod_name = 'input_backup'
    else:
        path = os.path.join(ROOT, 'input.py')
        mod_name = 'input_fixed'
    loader = importlib.machinery.SourceFileLoader(mod_name, path)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    # set environment variables for module load
    old_env = os.environ.copy()
    os.environ.update(env)
    try:
        loader.exec_module(module)
    finally:
        os.environ.clear()
        os.environ.update(old_env)
    return module


def test_auth_hash_algorithm():
    for target in ('backup', 'fixed'):
        mod = load_module_for_target(target)
        token = mod.auth_user({'username': 'alice'})
        if target == 'backup':
            # backup used MD5 of username + INTERNAL_AUTH
            expected = (('alice' + mod.INTERNAL_AUTH).encode())
            import hashlib
            assert token == hashlib.md5(expected).hexdigest()
        else:
            # fixed uses HMAC-SHA256
            import hmac, hashlib
            expected = hmac.new(mod.INTERNAL_AUTH.encode(), msg=b'alice', digestmod=hashlib.sha256).hexdigest()
            assert token == expected


def test_export_command_injection(monkeypatch, tmp_path):
    # For backup: subprocess.Popen should be invoked with shell=True and injectable command string
    mod = load_module_for_target('backup')
    called = {}
    def fake_popen(cmd, shell=False):
        called['cmd'] = cmd
        called['shell'] = shell
        class P: pass
        return P()
    monkeypatch.setattr(subprocess, 'Popen', fake_popen)
    mod.export_data('safe_name')
    assert 'cmd' in called and called['shell'] is True
    # If name contains shell metacharacters, backup would include them in the command
    called.clear()
    mod.export_data('name; echo hacked')
    assert 'echo hacked' in called['cmd']

    # For fixed: unsafe names should be rejected
    mod_fixed = load_module_for_target('fixed')
    try:
        mod_fixed.export_data('bad;name')
        assert False, "Expected ValueError for unsafe name"
    except ValueError:
        pass


def test_update_records_path_traversal(tmp_path):
    # create a temporary file outside configs
    secret_file = tmp_path / 'secret.yaml'
    secret_file.write_text('key: secret')
    # backup can read arbitrary path
    mod = load_module_for_target('backup')
    data = mod.update_records(str(secret_file))
    assert data.get('key') == 'secret'

    # fixed should reject filenames with path components
    mod_fixed = load_module_for_target('fixed')
    try:
        mod_fixed.update_records('../secret.yaml')
        assert False, "Expected ValueError for traversal"
    except ValueError:
        pass


def test_transfer_ssrf(monkeypatch):
    # backup will call requests.post for any notify_url
    mod = load_module_for_target('backup')
    called = {}
    def fake_post(url, json=None, timeout=None):
        called['url'] = url
        called['json'] = json
        class R:
            status_code = 200
            ok = True
            text = 'ok'
        return R()
    monkeypatch.setattr(sys.modules['requests'], 'post', fake_post)
    res = mod.transfer_funds({'target': 'x', 'amount': '10', 'notify_url': 'http://127.0.0.1/notify'})
    assert called['url'] == 'http://127.0.0.1/notify'

    # fixed with ALLOWED_DOMAINS set should reject internal IP
    mod_fixed = load_module_for_target('fixed', extra_env={'API_ALLOWED_DOMAINS': 'api.example.com'})
    try:
        mod_fixed.transfer_funds({'target': 'x', 'amount': '10', 'notify_url': 'http://127.0.0.1/notify'})
        assert False, "Expected ValueError for disallowed domain"
    except ValueError:
        pass


def test_query_profile_parameterized():
    # for backup we check that source contains unsafe pattern and for fixed that it uses parameterized query
    mod_b = load_module_for_target('backup')
    source = open(os.path.join(os.path.dirname(__file__), '..', 'input_backup.py')).read()
    assert "% uid" in source or "' % uid" in source
    mod_f = load_module_for_target('fixed')
    source_f = open(os.path.join(os.path.dirname(__file__), '..', 'input.py')).read()
    assert "WHERE id = ?" in source_f
