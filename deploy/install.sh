#!/usr/bin/env bash
# Installs the Trader's Workbook team portal on an Ubuntu or Debian server.
# Sets up Python virtualenv, Gunicorn systemd service, Caddy HTTPS, firewall, and nightly backups.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Run this with sudo:  sudo bash deploy/install.sh"
  exit 1
fi

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP=/opt/tw-portal
ENV_DIR=/etc/tw-portal

echo "Trader's Workbook team portal: server install"
echo
read -rp "Portal address, for example team.yourdomain.com: " DOMAIN
if ! [[ "$DOMAIN" =~ ^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,}$ ]]; then
  echo "That does not look like a domain name."; exit 1
fi
read -rp "Initial CEO/Admin username [ceo]: " LOGIN
LOGIN="${LOGIN:-ceo}"
if ! [[ "$LOGIN" =~ ^[A-Za-z0-9._-]{3,40}$ ]]; then
  echo "Use 3-40 letters, numbers, dots, dashes and underscores."; exit 1
fi
read -rsp "Choose an admin password (at least 12 characters): " PASS; echo
read -rsp "Type it again: " PASS2; echo
if [ "$PASS" != "$PASS2" ]; then echo "The passwords do not match."; exit 1; fi
if [ "${#PASS}" -lt 12 ]; then echo "The password is too short (minimum 12 characters)."; exit 1; fi

echo
echo "Checking that $DOMAIN points to this server..."
SERVER_IP="$(curl -4 -s --max-time 8 https://api.ipify.org || true)"
DOMAIN_IP="$(getent ahostsv4 "$DOMAIN" 2>/dev/null | awk '{print $1; exit}' || true)"
if [ -n "$SERVER_IP" ] && [ -n "$DOMAIN_IP" ] && [ "$SERVER_IP" != "$DOMAIN_IP" ]; then
  echo "Warning: $DOMAIN points to $DOMAIN_IP but this server is $SERVER_IP."
  read -rp "Continue anyway? [y/N] " OK
  [ "${OK:-n}" = "y" ] || exit 1
elif [ -z "$DOMAIN_IP" ]; then
  echo "Warning: $DOMAIN does not resolve yet."
  read -rp "Continue anyway? [y/N] " OK
  [ "${OK:-n}" = "y" ] || exit 1
fi

echo "Setting the time zone to India time..."
timedatectl set-timezone Asia/Kolkata || true

echo "Installing system packages..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y python3 python3-venv python3-pip ufw curl gpg debian-keyring debian-archive-keyring apt-transport-https cron

if ! command -v caddy >/dev/null 2>&1; then
  echo "Installing Caddy from its official repository..."
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor --yes -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
  chmod o+r /usr/share/keyrings/caddy-stable-archive-keyring.gpg /etc/apt/sources.list.d/caddy-stable.list
  apt-get update -y
  apt-get install -y caddy
fi

echo "Installing the portal to $APP..."
id -u twportal >/dev/null 2>&1 || useradd --system --home "$APP" --shell /usr/sbin/nologin twportal
mkdir -p "$APP" "$APP/data" "$APP/uploads" "$ENV_DIR"
cp -r "$SRC/app" "$SRC/worker" "$SRC/scripts" "$SRC/context" "$APP/"
cp "$SRC/wsgi.py" "$SRC/server.py" "$SRC/engine.py" "$SRC/requirements.txt" "$APP/"
cp -n "$SRC/data/team.csv" "$SRC/data/tasks.csv" "$APP/data/" || true
if [ -f "$SRC/data/portal.db" ] && [ ! -f "$APP/data/portal.db" ]; then
  cp "$SRC/data/portal.db" "$APP/data/portal.db"
fi
if [ -d "$SRC/uploads" ]; then
  cp -rn "$SRC/uploads/." "$APP/uploads/" || true
fi
rm -rf "$APP/import"
cp -r "$SRC/import" "$APP/import"

python3 -m venv "$APP/.venv"
"$APP/.venv/bin/pip" install --no-cache-dir -r "$APP/requirements.txt"

if [ ! -f "$ENV_DIR/portal.env" ]; then
  SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
  umask 077
  cat > "$ENV_DIR/portal.env" << ENV
TW_ENV=production
TW_DEBUG=0
TW_HOST=127.0.0.1
TW_PORT=8000
TW_NO_BROWSER=1
TW_TRUST_PROXY=1
TW_SESSION_COOKIE_SECURE=1
TW_SCOPE_LABEL=Private. Login required.
TW_DATA_DIR=$APP/data
TW_UPLOAD_DIR=$APP/uploads
TW_IMPORT_DIR=$APP/import
TW_CONTEXT_DIR=$APP/context
TW_SECRET_KEY=$SECRET_KEY
ENV
fi
chmod 600 "$ENV_DIR/portal.env"

chown -R twportal:twportal "$APP"

# Initialize DB and create initial admin safely without passing password on CLI args
set -a
# shellcheck source=/dev/null
source "$ENV_DIR/portal.env"
set +a
TW_ADMIN_PASS_TEMP="$PASS" "$APP/.venv/bin/python" - "$LOGIN" << 'PY'
import os, sys
from app.config import load_config
from app.db.connection import db_connection, db_transaction
from app.db.repositories import create_user, get_user_by_username
from app.db.schema import init_db
from app.security.auth import hash_password

cfg = load_config()
init_db(cfg.db_path, cfg.data_dir, cfg.upload_dir)
username = sys.argv[1]
pw_hash = hash_password(os.environ["TW_ADMIN_PASS_TEMP"])
with db_connection(cfg.db_path) as conn:
    exists = get_user_by_username(conn, username) is not None
if not exists:
    with db_transaction(cfg.db_path) as conn:
        create_user(conn, username, "CEO", "admin", pw_hash)
PY
unset PASS PASS2
chown -R twportal:twportal "$APP"

cp "$SRC/deploy/tw-portal.service" /etc/systemd/system/tw-portal.service
cp "$SRC/deploy/tw-engine.service" /etc/systemd/system/tw-engine.service
install -m 755 "$SRC/deploy/backup.sh" /usr/local/bin/tw-portal-backup.sh
echo "30 2 * * * root /usr/local/bin/tw-portal-backup.sh >> /var/log/tw-portal-backup.log 2>&1" > /etc/cron.d/tw-portal-backup
chmod 644 /etc/cron.d/tw-portal-backup
systemctl daemon-reload
systemctl enable --now tw-portal

echo "Setting up HTTPS reverse proxy..."
cat > /etc/caddy/Caddyfile << CADDY
$DOMAIN {
	encode gzip
	request_body {
		max_size 120MB
	}
	header {
		Strict-Transport-Security "max-age=31536000; includeSubDomains"
		X-Frame-Options "DENY"
		X-Content-Type-Options "nosniff"
		-Server
	}
	reverse_proxy 127.0.0.1:8000
}
CADDY
caddy validate --config /etc/caddy/Caddyfile
systemctl enable caddy
systemctl restart caddy

echo "Turning on the firewall (SSH, HTTP, HTTPS only)..."
ufw allow OpenSSH >/dev/null 2>&1 || ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

echo
echo "Done. Open https://$DOMAIN and sign in as '$LOGIN'."
