#!/usr/bin/env bash
# Nightly atomic backup of the portal database and uploads. Keeps 14 days.
set -euo pipefail
APP="${APP_DIR:-/opt/tw-portal}"
DEST="${BACKUP_DIR:-/var/backups/tw-portal}"
mkdir -p "$DEST"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/data"
if [ -f "$APP/data/portal.db" ]; then
  python3 - "$APP/data/portal.db" "$TMP/data/portal.db" << 'PY'
import sqlite3, sys
src = sqlite3.connect(sys.argv[1])
dst = sqlite3.connect(sys.argv[2])
try:
    src.backup(dst)
finally:
    dst.close()
    src.close()
PY
fi
cp -r "$APP/data/team.csv" "$APP/data/tasks.csv" "$TMP/data/" 2>/dev/null || true
STAMP="$(date +%F)"
tar czf "$DEST/tw-portal-$STAMP.tgz" -C "$TMP" data -C "$APP" uploads
find "$DEST" -name 'tw-portal-*.tgz' -mtime +14 -delete
echo "Backup written to $DEST/tw-portal-$STAMP.tgz"
