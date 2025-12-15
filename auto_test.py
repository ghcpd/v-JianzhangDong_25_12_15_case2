import os
import sys
import subprocess
import platform
import datetime


def timestamp():
    return datetime.datetime.utcnow().isoformat() + "Z"


def run_script(script, target):
    # Use shell on Windows for .bat
    if platform.system().lower().startswith("win"):
        cmd = [script, target]
        proc = subprocess.run(cmd, capture_output=True, text=True, shell=False)
    else:
        cmd = [script, target]
        proc = subprocess.run(cmd, capture_output=True, text=True, shell=False)
    return proc.returncode, proc.stdout + proc.stderr


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    logs_dir = os.path.join(here, "logs")
    os.makedirs(logs_dir, exist_ok=True)
    log_file = os.path.join(logs_dir, "test_run.log")

    if platform.system().lower().startswith("win"):
        tester = os.path.join(here, "run_test.bat")
    else:
        tester = os.path.join(here, "run_test.sh")

    targets = [
        os.path.join(here, "input_backup.py"),
        os.path.join(here, "input.py"),
    ]

    overall = {
        'input_backup.py': None,
        'input.py': None,
    }

    with open(log_file, "a", encoding="utf-8") as lf:
        lf.write(f"=== AUTO_TEST RUN: {timestamp()} ===\n")
        for t in targets:
            lf.write(f"--- Running tests for: {os.path.basename(t)} at {timestamp()} ---\n")
            code, out = run_script(tester, t)
            lf.write(out + "\n")
            lf.write(f"Exit code: {code}\n")
            status = "TEST PASSED" if code == 0 else "TEST FAILED"
            lf.write(f"{status}\n")
            lf.write("\n")
            overall[os.path.basename(t)] = code

        # Determine final overall status: expect input_backup to fail and input.py to pass
        backup_code = overall.get('input_backup.py')
        fixed_code = overall.get('input.py')
        if backup_code is None or fixed_code is None:
            final = "TEST FAILED"
        else:
            if backup_code != 0 and fixed_code == 0:
                final = "TEST PASSED"
            else:
                final = "TEST FAILED"
        lf.write(f"=== FINAL STATUS: {final} at {timestamp()} ===\n")

    print(final)
    return 0 if final == "TEST PASSED" else 2


if __name__ == '__main__':
    rc = main()
    sys.exit(rc)
