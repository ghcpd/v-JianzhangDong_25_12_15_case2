#!/usr/bin/env bash
PY=${PY:-python3}
TARGET=${1:-input.py}
"$PY" "$(dirname "$0")/test_runner.py" "$TARGET"
exit $?
