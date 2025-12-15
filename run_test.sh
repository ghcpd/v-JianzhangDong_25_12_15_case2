#!/usr/bin/env bash
set -euo pipefail
# Run basic import test; forward optional filename arg
if [ $# -eq 0 ]; then
  python -u test_import.py
else
  python -u test_import.py "$1"
fi
