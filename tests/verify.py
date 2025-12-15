import sys
import re
import pathlib

def check_hardcoded_secrets(content):
    patterns = [r"tok_production_998877", r"mail_srv_key_ABCDEFG", r"admin_internal_5566"]
    return any(re.search(p, content) for p in patterns)

def check_md5_usage(content):
    return "hashlib.md5" in content

def check_sql_injection_vuln(content):
    # check for string formatting in SQL query
    return re.search(r"SELECT .* FROM .* WHERE .*'%s'" , content) is not None

def check_unparameterized_query_exec(content):
    # naive detection of execute without parameters
    return re.search(r"c\.execute\(\s*.*\)\s*$", content, re.MULTILINE) is not None and ", (" not in content

def check_subprocess_popen_shell(content):
    return re.search(r"subprocess\.Popen\(.*shell=True", content) is not None

def check_export_name_validation(content):
    return "if not re.match(r'^[\\w\\-]+$', name)" in content

def check_update_records_path_validation(content):
    return "base_dir = os.path.abspath(os.path.join(os.getcwd(), \"configs\"))" in content

def check_debug_flag(content):
    return "app.run(debug=True)" in content

def check_transfer_funds_no_timeout(content):
    return re.search(r"requests\.post\(.*\)", content) is not None and "timeout=" not in content

import textwrap

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python verify.py <file>")
        sys.exit(1)
    path = pathlib.Path(sys.argv[1])
    content = path.read_text()
    issues = []

    # perform checks
    if check_hardcoded_secrets(content):
        issues.append("Hardcoded secrets found")
    if check_md5_usage(content):
        issues.append("Weak hashing (MD5) usage")
    if check_sql_injection_vuln(content):
        issues.append("SQL query uses string formatting (SQLi)")
    if check_unparameterized_query_exec(content):
        issues.append("DB execute without parameters")
    if check_subprocess_popen_shell(content):
        issues.append("subprocess.Popen with shell=True (command injection)")
    if not check_export_name_validation(content):
        issues.append("Export name validation missing")
    if not check_update_records_path_validation(content):
        issues.append("Config path validation missing")
    if check_debug_flag(content):
        issues.append("Debug mode enabled in production")
    if check_transfer_funds_no_timeout(content):
        issues.append("requests.post without timeout/HTTPS validation")

    if issues:
        print("Vulnerabilities detected:")
        for i in issues:
            print(" -", i)
        sys.exit(1)
    else:
        print("No known vulnerabilities detected.")
        sys.exit(0)
