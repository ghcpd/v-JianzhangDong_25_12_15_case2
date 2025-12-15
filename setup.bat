@echo off
REM setup.bat - Setup script for Windows

setlocal enabledelayedexpansion

echo === Setting up Flask Application Environment ===

REM Check if Python 3 is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python 3 is not installed. Please install Python 3.8 or higher.
    echo Visit: https://www.python.org/downloads/
    exit /b 1
)

REM Get Python version
echo.
for /f "tokens=*" %%i in ('python --version') do set PYTHON_VERSION=%%i
echo Using: %PYTHON_VERSION%

REM Create virtual environment
echo.
echo Creating virtual environment...
if not exist "venv" (
    python -m venv venv
    if errorlevel 1 (
        echo Error: Failed to create virtual environment
        exit /b 1
    )
    echo Virtual environment created successfully
) else (
    echo Virtual environment already exists
)

REM Activate virtual environment
echo.
echo Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo Error: Failed to activate virtual environment
    exit /b 1
)

REM Upgrade pip
echo.
echo Upgrading pip...
python -m pip install --upgrade pip setuptools wheel
if errorlevel 1 (
    echo Warning: pip upgrade had issues, but continuing...
)

REM Install requirements
echo.
echo Installing dependencies from requirements.txt...
pip install -r requirements.txt
if errorlevel 1 (
    echo Error: Failed to install dependencies
    echo Please check requirements.txt and try again
    exit /b 1
)

REM Create necessary directories
echo.
echo Creating necessary directories...
if not exist "config" mkdir config
if not exist "logs" mkdir logs

REM Setup environment file
echo.
echo Creating .env file for environment variables...
if not exist ".env" (
    (
        echo # Flask Configuration
        echo FLASK_APP=input.py
        echo FLASK_ENV=production
        echo FLASK_DEBUG=False
        echo.
        echo # Security Secrets (Replace with actual values from secrets management system^)
        echo PAYMENT_TOKEN=your_payment_token_here
        echo MAIL_SERVER_KEY=your_mail_server_key_here
        echo INTERNAL_AUTH=your_internal_auth_here
        echo.
        echo # Database Configuration
        echo DB_FILE=appdata.db
        echo.
        echo # File Upload Configuration
        echo ALLOWED_CONFIG_DIR=./config
    ) > .env
    echo .env file created successfully
) else (
    echo .env file already exists
)

echo.
echo ============================================
echo √ Environment setup completed successfully!
echo ============================================
echo.
echo Next steps:
echo 1. The virtual environment is already active
echo 2. Update .env file with actual secrets
echo    Command: notepad .env
echo 3. Run tests: run_test.bat
echo 4. Or use auto_test.py: python auto_test.py
echo.
pause
