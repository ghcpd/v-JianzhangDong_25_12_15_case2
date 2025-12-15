import os
import subprocess
import datetime
import platform

# Create logs directory
os.makedirs("logs", exist_ok=True)

log_file = "logs/test_run.log"

def log(message):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_file, "a") as f:
        f.write(f"[{timestamp}] {message}\n")

def run_test(file_name):
    if platform.system() == "Windows":
        cmd = ["run_test.bat", file_name]
    else:
        cmd = ["bash", "run_test.sh", file_name]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    output = result.stdout + result.stderr
    log(f"Testing {file_name}")
    log(f"Output: {output.strip()}")
    status = "TEST PASSED" if "TEST PASSED" in output else "TEST FAILED"
    log(f"Status: {status}")
    return status == "TEST PASSED"

# Test input_backup
backup_passed = run_test("input_backup")

# Test input
input_passed = run_test("input")

overall_status = "TEST PASSED" if backup_passed == False and input_passed == True else "TEST FAILED"
log(f"Overall: {overall_status}")