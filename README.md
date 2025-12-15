# Secureed Application and Test Suite

Overview
- input.py: Hardened and secure version of the Flask application.
- input_backup.py: Exact backup copy of the original, insecure source for comparison.
- test_runner.py: Programmatic security checks (SQLi, command injection, SSRF/token exfil, LFI, insecure hashing, debug, hardcoded secrets).
- run_test.sh / run_test.bat: Platform-specific wrappers to run test_runner.py against a target file.
- auto_test.py: Detects platform, runs tests for both input_backup.py and input.py, and writes consolidated logs to logs/test_run.log.
- report.json: Detailed vulnerability report describing fixes applied to input.py.
- setup.sh: Convenience script to create a virtualenv, install deps, and create sample data.
- requirements.txt: Python dependencies.
- Dockerfile: Container image for the secured application.

Quick setup

Linux / macOS
1. Copy .env.example to .env and fill in real secrets or export required environment variables:

   cp .env.example .env
   export PAYMENT_TOKEN="your_payment_token"
   export MAIL_SERVER_KEY="your_mail_key"
   export INTERNAL_AUTH="your_internal_secret"
   export ADMIN_API_KEY="your_admin_api_key"
   export ALLOWED_NOTIFY_DOMAINS="127.0.0.1,localhost"

2. Run the setup script to create a venv and sample data:

   ./setup.sh

3. Run the secured application (ensure environment variables are set):

   python input.py

Windows (PowerShell)
1. Set environment variables in PowerShell:

   $env:PAYMENT_TOKEN = "your_payment_token"
   $env:MAIL_SERVER_KEY = "your_mail_key"
   $env:INTERNAL_AUTH = "your_internal_secret"
   $env:ADMIN_API_KEY = "your_admin_api_key"
   $env:ALLOWED_NOTIFY_DOMAINS = "127.0.0.1,localhost"

2. Create sample data by running the Python snippet from setup.sh (or run setup.sh in WSL).

Running tests

- Run tests for a single target (default input.py):
  - Linux/macOS: ./run_test.sh [path/to/target]
  - Windows: run_test.bat [path\to\target]

- Automatic tests for both files and consolidated logging:
  - Linux/macOS / Windows: python auto_test.py

Logs
- Test outputs are appended to logs/test_run.log. Each test run includes timestamps, per-file outputs and a final status line: TEST PASSED or TEST FAILED.

Notes
- The secured application requires the following environment variables to run: PAYMENT_TOKEN, MAIL_SERVER_KEY, INTERNAL_AUTH, ADMIN_API_KEY. This prevents secrets from being hardcoded in source control.
- The application enforces strict input validation for ZIP export names, parameterized SQL queries to prevent injection, restricted config file loading limited to the configs/ directory, and signed notifications to avoid token exfiltration.
