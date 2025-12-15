#!/usr/bin/env bash
set -euo pipefail

LOG_DIR="logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/test_run.log"
: > "$LOG_FILE"

TEST_FILES=("input_backup.py" "input.py")

overall=0
overall=0
for f in "${TEST_FILES[@]}"; do
  echo "$(date '+%Y-%m-%d %H:%M:%S') - Testing $f" | tee -a "$LOG_FILE"
  python tests/verify.py "$f" >> "$LOG_FILE" 2>&1
  rc=$?
  if [[ "$f" == "input_backup.py" ]]; then
    if [[ $rc -eq 0 ]]; then
      echo "$(date '+%Y-%m-%d %H:%M:%S') - $f was expected to fail but passed" | tee -a "$LOG_FILE"
      overall=1
    else
      echo "$(date '+%Y-%m-%d %H:%M:%S') - $f failed as expected" | tee -a "$LOG_FILE"
    fi
  else
    if [[ $rc -eq 0 ]]; then
      echo "$(date '+%Y-%m-%d %H:%M:%S') - $f passed as expected" | tee -a "$LOG_FILE"
    else
      echo "$(date '+%Y-%m-%d %H:%M:%S') - $f was expected to pass but failed" | tee -a "$LOG_FILE"
      overall=1
    fi
  fi
done

exit $overall
