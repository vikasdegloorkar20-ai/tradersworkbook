# Production Deployment Guide

## Hosting Platform Evaluation

Because Trader's Workbook Team Portal stores work logs in **SQLite (`portal.db`)** and attachments on **disk (`uploads/`)** (up to 100 MB per submission), persistent writable disk storage is mandatory.

| Platform | Compatibility | Notes |
|---|---|---|
| **Render** | **Recommended** (Starter plan + Persistent Disk) | Render's **Free** web service tier has an ephemeral filesystem and wipes SQLite/uploads on deploy or spin-down. Use a **Starter** Web Service with a Persistent Disk mounted at `/var/data` (configured in `render.yaml`). |
| **Railway** | **Recommended** (with Persistent Volume) | Attach a Railway Volume mounted at `/var/data`, set `TW_DATA_DIR=/var/data/data` and `TW_UPLOAD_DIR=/var/data/uploads`, and keep **1 replica** (SQLite cannot be shared across multiple containers). |
| **Ubuntu VPS (Caddy + systemd)** | **Supported** | Self-hosted single-node deployment using `deploy/install.sh` with Gunicorn, automatic Caddy HTTPS, UFW firewall, and nightly `sqlite3.backup()` cron jobs. |
| **Vercel Hobby** | **Not compatible as-is** | Vercel Serverless Functions use a read-only/ephemeral filesystem, enforce a **4.5 MB** request payload limit, have short execution timeouts, and cannot run the `worker/engine.py` daemon. Deploying on Vercel would require migrating to managed PostgreSQL + S3/Blob storage + an external worker. |

---

## Option 1: Deploy to Render (Blueprint or Manual)

1. Push the repository (without `.env`, `*.db`, or `uploads/`) to GitHub/GitLab.
2. In Render, create a new **Blueprint** (or **Web Service**) pointing to this repository (`render.yaml` is included at the root).
3. Ensure a **Persistent Disk** is attached at `/var/data`.
4. Set required environment variables in the Render dashboard:
   - `TW_ENV=production`
   - `TW_DEBUG=0`
   - `TW_SESSION_COOKIE_SECURE=1`
   - `TW_TRUST_PROXY=1`
   - `TW_DATA_DIR=/var/data/data`
   - `TW_UPLOAD_DIR=/var/data/uploads`
   - `TW_SECRET_KEY` (auto-generated via `render.yaml` or `python -c "import secrets; print(secrets.token_hex(32))"`)
   - `TW_ADMIN_USERNAME=ceo` and `TW_ADMIN_PASSWORD=<strong-12+-char-password>` (for first boot; you can remove `TW_ADMIN_PASSWORD` after the first account is created).
5. On first boot against a fresh Persistent Disk, the app automatically creates `/var/data/data/portal.db` and `/var/data/uploads/`, seeds `team.csv` and `tasks.csv` from `./data`, creates the initial admin user from `TW_ADMIN_USERNAME` / `TW_ADMIN_PASSWORD`, and loads `import/manifest.csv`. (If migrating an existing local `portal.db` and `uploads/`, copy them to `/var/data/data` and `/var/data/uploads` via Render Shell and restart.)
6. Verify `https://<your-app>.onrender.com/health` returns `{"status": "ok"}`.

---

## Option 2: Deploy to Railway

1. Create a new Railway project from the repository (`railway.toml` and `Procfile` are included).
2. Attach a **Volume** mounted at `/var/data` and ensure **Replicas = 1**.
3. Set environment variables in Railway Variables:
   - `TW_ENV=production`
   - `TW_DEBUG=0`
   - `TW_SESSION_COOKIE_SECURE=1`
   - `TW_TRUST_PROXY=1`
   - `TW_DATA_DIR=/var/data/data`
   - `TW_UPLOAD_DIR=/var/data/uploads`
   - `TW_SECRET_KEY=<64-hex-char-random-string>`
   - `TW_ADMIN_USERNAME=ceo`
   - `TW_ADMIN_PASSWORD=<strong-12+-char-password>`
4. Startup command (auto-read from `railway.toml` / `Procfile`):
   `gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 8 --timeout 120 wsgi:app`
5. Railway provides automatic HTTPS and checks `/health`.

---

## Option 3: Deploy to Ubuntu / Debian VPS

1. Point an `A` DNS record (e.g. `team.yourdomain.com`) to your server IP.
2. Copy the deployable project archive to `/root/` and unpack it.
3. Run the installer:

```bash
cd tw-portal-server
sudo bash deploy/install.sh
```

The installer:
- Creates `/opt/tw-portal/.venv` and installs `requirements.txt`
- Generates a random `TW_SECRET_KEY` in `/etc/tw-portal/portal.env` (`chmod 600`)
- Prompts securely for your initial CEO admin password and provisions the user in `portal.db`
- Configures `tw-portal.service` (Gunicorn on `127.0.0.1:8000`)
- Configures Caddy HTTPS reverse proxy and UFW firewall (ports 22, 80, 443)
- Schedules nightly atomic backups at 02:30 to `/var/backups/tw-portal`

### Migrating Existing Local Data (`portal.db` + `uploads/`)

Stop the local server first, then copy your existing database and uploads to your server's `TW_DATA_DIR` / `TW_UPLOAD_DIR`:

```bash
# On VPS:
systemctl stop tw-portal
cp /root/portal.db /opt/tw-portal/data/portal.db
cp -r /root/uploads/. /opt/tw-portal/uploads/
chown -R twportal:twportal /opt/tw-portal
/opt/tw-portal/.venv/bin/python /opt/tw-portal/scripts/init_db.py
systemctl start tw-portal
```

### Enabling the Background Team Engine on VPS (Optional)

```bash
mkdir -p /etc/tw-portal
umask 077
printf 'ANTHROPIC_API_KEY=YOUR_KEY\nTW_MODEL=claude-sonnet-4-20250514\nTW_MAX_TASKS_PER_DAY=6\n' > /etc/tw-portal/engine.env
chmod 600 /etc/tw-portal/engine.env
systemctl enable --now tw-engine
```

### Updating a VPS Deployment

Unpack the updated release and run:

```bash
sudo bash deploy/update.sh
```

`update.sh` runs an atomic backup first, preserves `portal.db`, `uploads/`, `team.csv`, `tasks.csv`, and `/etc/tw-portal/portal.env`, updates Python dependencies, runs `scripts/init_db.py`, and restarts services.
