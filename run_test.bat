@echo off
set TEST_TARGET=backup
pytest -q tests
if %ERRORLEVEL% NEQ 0 exit /b %ERRORLEVEL%
set TEST_TARGET=fixed
pytest -q tests
if %ERRORLEVEL% NEQ 0 exit /b %ERRORLEVEL%
echo All tests executed
