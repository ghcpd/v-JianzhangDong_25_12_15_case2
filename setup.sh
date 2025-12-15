#!/usr/bin/env bash
set -euo pipefail

echo "Setting up virtual environment and installing dependencies..."
PY=${PY:-python3}
VENV_DIR=".venv"
if [ ! -d "$VENV_DIR" ]; then
  "$PY" -m venv "$VENV_DIR"
fi
source "$VENV_DIR/bin/activate"
pip install --upgrade pip
pip install -r requirements.txt

echo "Preparing sample configuration and database..."
mkdir -p configs
cat > configs/sample.yaml <<'YAML'
# Example config
app_setting: demo
YAML

mkdir -p secrets_outside
echo "TOP-SECRET-123" > secrets_outside/secret.txt

python - <<'PY'
import sqlite3
conn = sqlite3.connect('appdata.db')
c = conn.cursor()
try:
    c.execute('CREATE TABLE profiles (id TEXT PRIMARY KEY, name TEXT, balance REAL)')
except Exception:
    pass
c.execute("INSERT OR REPLACE INTO profiles (id,name,balance) VALUES (?,?,?)", ('1','Alice',100.0))
c.execute("INSERT OR REPLACE INTO profiles (id,name,balance) VALUES (?,?,?)", ('2','Bob',200.0))
conn.commit()
conn.close()
print('Created sample appdata.db')
PY

cat > .env.example <<'ENV'
# Copy this file to .env and set secure values
PAYMENT_TOKEN=replace_me
MAIL_SERVER_KEY=replace_me
INTERNAL_AUTH=replace_me
ADMIN_API_KEY=replace_me
ALLOWED_NOTIFY_DOMAINS=127.0.0.1,localhost
ENV

echo "Setup complete. Review .env.example and provide real secrets in environment before running the app."
