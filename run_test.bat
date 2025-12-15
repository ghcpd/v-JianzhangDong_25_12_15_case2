@echo off
REM Run basic import test; forward optional filename arg
IF "%1"=="" (
  python -u test_import.py
) ELSE (
  python -u test_import.py %1
)
