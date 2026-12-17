#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if [ -x ".venv/bin/python" ]; then
  .venv/bin/python server.py
elif command -v python3 >/dev/null 2>&1; then
  python3 server.py
else
  echo "Python 3 is not installed. Install Python 3.10+ and run: pip install -r requirements.txt"
  exit 1
fi
