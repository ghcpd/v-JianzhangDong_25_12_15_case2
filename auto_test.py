import os
import sys
import subprocess
from datetime import datetime

# Determine environment
is_windows = os.name == 'nt'
# Detect docker by checking /.dockerenv or container environment variable
is_docker = os.path.exists('/.dockerenv')

# Choose script
if is_windows:
    script = 'run_test.bat'
else:
    script = 'run_test.sh'

# Ensure logs directory exists
log_dir = 'logs'
os.makedirs(log_dir, exist_ok=True)
log_file = os.path.join(log_dir, 'test_run.log')

# Run tests for both files
# The run_test.* scripts already iterate over both input_backup.py and input.py
# We will call the appropriate script and then parse the log to determine overall status

print(f"Running tests using {script} (docker={is_docker}, windows={is_windows})")

# Run the script
proc = subprocess.run([script], shell=True)

# After running, parse log for final status lines
status = 'UNKNOWN'
try:
    with open(log_file, 'r') as f:
        lines = f.read().splitlines()
        # Look for last occurrence of TEST PASSED or TEST FAILED
        for l in reversed(lines):
            if 'TEST PASSED' in l:
                status = 'PASSED'
                break
            if 'TEST FAILED' in l:
                status = 'FAILED'
                break
except Exception as e:
    print('Could not read log file:', e)

print('\n')
print(f'==> Final status: {status}')

sys.exit(0 if status == 'PASSED' else 1)
