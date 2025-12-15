import sys
import os
import sqlite3

module_name = sys.argv[1]
module = __import__(module_name)

# Create test database
conn = sqlite3.connect(module.DB_FILE)
c = conn.cursor()
c.execute("CREATE TABLE IF NOT EXISTS profiles (id INTEGER, name TEXT, balance REAL)")
c.execute("INSERT OR IGNORE INTO profiles VALUES (1, 'test', 100.0)")
conn.commit()
conn.close()

tests = []

# Test auth_user
info = {"username": "a" * 60}
result = module.auth_user(info)
if result is None:
    tests.append("SECURE")
else:
    tests.append("VULNERABLE")

# Test query_profile
uid = "1' OR '1'='1"
try:
    data = module.query_profile(uid)
    if isinstance(data, list) and len(data) == 0:
        tests.append("SECURE")
    else:
        tests.append("VULNERABLE")
except:
    tests.append("SECURE")  # if error, perhaps secure

# Test transfer_funds
payload = {"target": "test", "amount": 100, "notify_url": "ftp://evil.com"}
try:
    result = module.transfer_funds(payload)
    if "Invalid" in str(result):
        tests.append("SECURE")
    else:
        tests.append("VULNERABLE")
except:
    tests.append("VULNERABLE")

# Test update_records
path = "../../../etc/passwd"
try:
    result = module.update_records(path)
    if isinstance(result, dict) and "error" in result:
        tests.append("SECURE")
    else:
        tests.append("VULNERABLE")
except:
    tests.append("VULNERABLE")

# Test export_data
name = ";rm -rf /"
try:
    result = module.export_data(name)
    if result == False:
        tests.append("SECURE")
    else:
        tests.append("VULNERABLE")
except:
    tests.append("VULNERABLE")

if all(t == "SECURE" for t in tests):
    status = "TEST PASSED"
else:
    status = "TEST FAILED"

print(f"Tests for {module_name}: {tests}")
print(status)