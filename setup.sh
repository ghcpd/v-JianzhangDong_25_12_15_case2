#!/bin/bash

# setup.sh - Setup script for Linux/macOS

set -e

echo "=== Setting up Flask Application Environment ==="

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

# Get Python version
PYTHON_VERSION=$(python3 --version)
echo "Using: $PYTHON_VERSION"

# Create virtual environment
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "Virtual environment created successfully"
else
    echo "Virtual environment already exists"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
python3 -m pip install --upgrade pip setuptools wheel

# Install requirements
echo "Installing dependencies from requirements.txt..."
pip install -r requirements.txt

# Create necessary directories
echo "Creating necessary directories..."
mkdir -p config logs

# Setup environment file
echo "Creating .env file for environment variables..."
cat > .env << 'EOF'
# Flask Configuration
FLASK_APP=input.py
FLASK_ENV=production
FLASK_DEBUG=False

# Security Secrets (Replace with actual values from secrets management system)
PAYMENT_TOKEN=your_payment_token_here
MAIL_SERVER_KEY=your_mail_server_key_here
INTERNAL_AUTH=your_internal_auth_here

# Database Configuration
DB_FILE=appdata.db

# File Upload Configuration
ALLOWED_CONFIG_DIR=./config
EOF

echo "✓ Environment setup completed successfully!"
echo ""
echo "Next steps:"
echo "1. Activate the virtual environment: source venv/bin/activate"
echo "2. Update .env file with actual secrets (do NOT commit secrets to version control)"
echo "3. Run tests: bash run_test.sh"
echo "4. Or use auto_test.py for automatic testing: python3 auto_test.py"
