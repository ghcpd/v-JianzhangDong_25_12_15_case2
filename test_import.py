import os
import sys
import importlib.util
os.environ.setdefault('FLASK_DEBUG','false')

path = sys.argv[1] if len(sys.argv) > 1 else 'input.py'
path = os.path.abspath(path)
if not os.path.exists(path):
    print('file_not_found', path)
    sys.exit(2)

try:
    spec = importlib.util.spec_from_file_location('mod', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print('import_ok')
except Exception as e:
    print('import_fail', e)
    sys.exit(1)
