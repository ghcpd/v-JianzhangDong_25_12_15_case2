# Security Audit and Fix for input.py

This project contains the original vulnerable Flask application (`input_backup.py`), the secured version (`input.py`), and tools for testing and deployment.

## Generated Files and Purposes

- `input_backup.py`: Backup of the original vulnerable source code.
- `input.py`: Secured version of the application with all vulnerabilities fixed.
- `report.json`: Detailed JSON report of identified vulnerabilities, fixes, and severities.
- `requirements.txt`: Python dependencies for the application.
- `Dockerfile`: Docker configuration for containerized deployment.
- `setup.sh`: Setup script for Linux/macOS environments.
- `run_test.sh`: Test execution script for Linux/macOS.
- `run_test.bat`: Test execution script for Windows.
- `auto_test.py`: Automated test runner that detects the environment and runs tests for both versions.
- `test_vulns.py`: Vulnerability testing script used by the test runners.
- `logs/test_run.log`: Log file containing test outputs and results.

## Setup Instructions

### Linux/macOS
1. Run `./setup.sh` to install Python and dependencies.
2. Set environment variables for secrets: `export PAYMENT_TOKEN=your_token`, etc.

### Windows
1. Install Python 3 from python.org.
2. Run `pip install -r requirements.txt`.
3. Set environment variables for secrets.

### Docker
1. Build the image: `docker build -t secure-app .`
2. Run the container: `docker run -p 5000:5000 secure-app`

## Running Tests

### Manual Test Execution
- **Linux/macOS**: `./run_test.sh input` or `./run_test.sh input_backup`
- **Windows**: `run_test.bat input` or `run_test.bat input_backup`

### Automated Testing
Run `python auto_test.py` to automatically detect the environment, test both versions, and log results.

## Checking Logs
View `logs/test_run.log` for detailed test outputs. Look for "TEST PASSED" or "TEST FAILED" at the end of each test run to determine success.