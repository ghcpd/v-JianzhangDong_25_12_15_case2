import os
import subprocess
import platform
import datetime

LOG_DIR = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'test_run.log')

def timestamp():
    return datetime.datetime.utcnow().isoformat() + 'Z'

def run_cmd(cmd, env=None, shell=False):
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, shell=shell, text=True)
    return proc.returncode, proc.stdout


def run_target_tests():
    results = []
    for target in ('backup', 'fixed'):
        env = os.environ.copy()
        env['TEST_TARGET'] = target
        env['PYTHONUNBUFFERED'] = '1'
        rc, out = run_cmd(['pytest', '-q', 'tests'], env=env)
        results.append((target, rc, out))
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp()}] TEST TARGET: {target}\n")
            f.write(out + '\n')
            f.write(f"[{timestamp()}] STATUS: {'TEST PASSED' if rc == 0 else 'TEST FAILED'}\n\n")
    return results


def run_platform_script():
    system = platform.system()
    if system == 'Windows':
        cmd = ['run_test.bat']
        shell = True
    else:
        cmd = ['./run_test.sh']
        shell = True
    rc, out = run_cmd(cmd, shell=shell)
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp()}] PLATFORM SCRIPT: {cmd}\n")
        f.write(out + '\n')
        f.write(f"[{timestamp()}] SCRIPT STATUS: {'TEST PASSED' if rc == 0 else 'TEST FAILED'}\n\n")
    return rc, out


def main():
    overall_ok = True
    results = run_target_tests()
    for target, rc, out in results:
        if rc != 0:
            overall_ok = False
    # Also run the platform script for completeness
    rc_script, _ = run_platform_script()
    if rc_script != 0:
        overall_ok = False
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp()}] FINAL: {'TEST PASSED' if overall_ok else 'TEST FAILED'}\n")
    print('TEST PASSED' if overall_ok else 'TEST FAILED')
    return 0 if overall_ok else 1

if __name__ == '__main__':
    raise SystemExit(main())
