#!/usr/bin/env bash
set -euo pipefail

# Create virtual environment and install dependencies
python3 -m venv venv
source venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt

# Run tests
bash run_test.sh
