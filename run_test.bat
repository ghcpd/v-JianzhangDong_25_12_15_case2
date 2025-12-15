@echo off
setlocal enabledelayedexpansion

echo Creating logs directory...
if not exist logs mkdir logs
set LOG_DIR=logs
set LOG_FILE=%LOG_DIR%\test_run.log
rem empty log file
> "%LOG_FILE%" (call )

set overall=0
set TEST_FILES=input_backup.py input.py
for %%f in (%TEST_FILES%) do (
  echo %date% %time% - Testing %%f
  echo %date% %time% - Testing %%f >> "%LOG_FILE%"
  python tests\verify.py %%f >> "%LOG_FILE%" 2>&1
  if "%%f"=="input_backup.py" (
    rem backup is expected to fail
    if !errorlevel! neq 0 (
      echo %date% %time% - %%f failed as expected >> "%LOG_FILE%"
    ) else (
      echo %date% %time% - %%f was expected to fail but passed >> "%LOG_FILE%"
      set overall=1
    )
  ) else (
    rem secure file expected to pass
    if !errorlevel! equ 0 (
      echo %date% %time% - %%f passed as expected >> "%LOG_FILE%"
    ) else (
      echo %date% %time% - %%f was expected to pass but failed >> "%LOG_FILE%"
      set overall=1
    )
  )
)

exit /b %overall%
