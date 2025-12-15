# Security Audit and Remediation

## Overview

This project contains a security-audited version of `input.py` along with artifacts to reproduce, test, and verify the fixes.

Files generated:

- `input_backup.py` — original file backup
- `input.py` — secured and updated source
- `report.json` — detailed vulnerability report and fixes
- `requirements.txt` — Python dependencies
- `Dockerfile` — Docker image to run the app
- `setup.sh` — setup script (Linux/macOS)
- `run_test.sh` — simple test script (Linux/macOS)
- `run_test.bat` — test script (Windows)
- `auto_test.py` — automatic test runner and logger
- `logs/test_run.log` — generated test log


## Setup

On Linux/macOS:

1. ./setup.sh
2. export required environment variables (PAYMENT_TOKEN, MAIL_SERVER_KEY, INTERNAL_AUTH, ADMIN_TOKEN)
3. python input.py

On Windows:

1. python -m venv .venv
2. .venv\Scripts\activate
3. pip install -r requirements.txt
4. set required environment variables
5. python input.py


## Running Tests

Linux/macOS:

chmod +x run_test.sh
./run_test.sh

Windows:

run_test.bat


## Automatic Tests

Run `python auto_test.py`. Logs will be saved to `logs/test_run.log` and include timestamps and final status lines indicating TEST PASSED or TEST FAILED.

