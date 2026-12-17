#!/usr/bin/env bash
# Updates application code, context, and dependencies while preserving portal.db, uploads, and env files.
set -euo pipefail
if [ "$(id -u)" -ne 0 ]; then echo "Run this with sudo:  sudo bash deploy/update.sh"; exit 1; fi

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP=/opt/tw-portal

/usr/local/bin/tw-portal-backup.sh
systemctl stop tw-engine 2>/dev/null || true
systemctl stop tw-portal

cp -r "$SRC/app" "$SRC/worker" "$SRC/scripts" "$APP/"
cp "$SRC/wsgi.py" "$SRC/server.py" "$SRC/engine.py" "$SRC/requirements.txt" "$APP/"
cp -r "$SRC/context/." "$APP/context/"
cp -n "$SRC/data/team.csv" "$SRC/data/tasks.csv" "$APP/data/" || true
if [ -d "$SRC/import" ]; then
  mkdir -p "$APP/import"
  cp -r "$SRC/import/." "$APP/import/"
fi

"$APP/.venv/bin/pip" install --no-cache-dir -r "$APP/requirements.txt"

set -a
# shellcheck source=/dev/null
source /etc/tw-portal/portal.env
set +a
"$APP/.venv/bin/python" "$APP/scripts/init_db.py"

chown -R twportal:twportal "$APP"
systemctl start tw-portal
systemctl is-enabled --quiet tw-engine 2>/dev/null && systemctl start tw-engine || true
echo "Updated successfully."
