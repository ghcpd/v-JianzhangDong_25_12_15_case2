@echo off
if "%1"=="" (
  set "TARGET=input.py"
) else (
  set "TARGET=%~1"
)
python "%~dp0test_runner.py" "%TARGET%"
exit /b %ERRORLEVEL%
