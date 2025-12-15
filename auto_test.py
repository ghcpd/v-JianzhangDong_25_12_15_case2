import os
import platform
import subprocess
import shlex
from datetime import datetime

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "test_run.log")

os.makedirs(LOG_DIR, exist_ok=True)

TEST_SCRIPTS = {
    "Linux": "./run_test.sh",
    "Darwin": "./run_test.sh",
    "Windows": "run_test.bat",
}


def log(msg):
    ts = datetime.utcnow().isoformat() + "Z"
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"{ts} {msg}\n")


def run_script_for_file(script, module_path):
    # Build command to run script with module_path passed as argument
    plat = platform.system()
    if plat == 'Windows':
        cmd = f"{script} {module_path}"
        shell = True
    else:
        cmd = f"{shlex.quote(script)} {shlex.quote(module_path)}"
        shell = True

    try:
        res = subprocess.run(cmd, shell=shell, check=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        out = res.stdout
        rc = res.returncode
    except Exception as e:
        out = str(e)
        rc = 255
    return rc, out



def detect_platform():
    sys_plat = platform.system()
    return sys_plat


def main():
    plat = detect_platform()
    script = TEST_SCRIPTS.get(plat, "./run_test.sh")

    overall_success = True

    for fname in ("input_backup.py", "input.py"):
        log(f"Starting test for {fname}")
        # Run the test script with the filename
        rc, out = run_script_for_file(script, fname)
        log(f"File: {fname}")
        log(f"Exit code: {rc}")
        log("Output:\n" + out.strip())
        status = "TEST PASSED" if rc == 0 else "TEST FAILED"
        log(f"Status: {status}")
        if rc != 0:
            overall_success = False

    final_status = "TEST PASSED" if overall_success else "TEST FAILED"
    log("FINAL STATUS: " + final_status)
    print(final_status)


if __name__ == "__main__":
    main()
