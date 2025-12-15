#!/usr/bin/env bash
set -e
export TEST_TARGET=backup
pytest -q tests || exit $?
export TEST_TARGET=fixed
pytest -q tests || exit $?
echo "All tests executed"