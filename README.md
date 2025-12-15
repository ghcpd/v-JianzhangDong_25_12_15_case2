Overview

This repository contains a secured version of input.py, a backup of the original file (input_backup.py), a test suite, and automation scripts to reproduce and verify the fixes.

Files generated:
- input.py: Secured application code (fixed vulnerabilities)
- input_backup.py: Original file copied before changes
- report.json: Structured vulnerability report (summary + detailed fixes)
- tests/test_security.py: Pytest tests that validate vulnerable behavior in input_backup.py and safe behavior in input.py
- requirements.txt: Python package dependencies
- run_test.sh: Script to run tests on Linux/macOS
- run_test.bat: Script to run tests on Windows
- auto_test.py: Automatic runner that detects environment, runs tests for backup and fixed code, and writes logs to logs/test_run.log
- logs/test_run.log: Test run logs (created by auto_test.py)
- Dockerfile: Build environment and run tests inside a container
- setup.sh: Convenience script to set up a virtual environment and install requirements
- report.json: The audit report explaining each fix

Setup

Linux / macOS:
1. Install Python 3.8+
2. Run: ./setup.sh

Windows (PowerShell):
1. python -m venv .venv
2. .\.venv\Scripts\Activate.ps1
3. pip install -r requirements.txt

Running tests

Linux/macOS:
- ./run_test.sh

Windows:
- run_test.bat

Running automatic test runner

- python auto_test.py

This will run the test suite for both input_backup.py and input.py, execute the platform test script, and append output to logs/test_run.log. The final status line will contain TEST PASSED or TEST FAILED.

Interpreting logs

- logs/test_run.log contains timestamped entries for each target (backup and fixed), the platform script run, and a final summary line with TEST PASSED or TEST FAILED.

Notes

- Secrets are now read from environment variables: PAYMENT_TOKEN, MAIL_SERVER_KEY, INTERNAL_AUTH, API_KEY, API_ALLOWED_DOMAINS, DB_FILE, FLASK_DEBUG
- Config files are read only from a local ./configs directory and filenames are validated
- Export archive names must match /^[A-Za-z0-9_-]+$/ to avoid command injection
