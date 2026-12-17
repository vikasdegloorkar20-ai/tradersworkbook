# Trader's Workbook Team Portal

Internal team portal for **Trader's Workbook**: team members log daily work against tasks and attach deliverables, while the CEO reviews submissions, approves or requests revisions, and exports work logs to CSV.

## Features

- **Today dashboard (`/`)**: Daily upload summary, team board, pending CEO decisions, recent entries, and background team engine status.
- **Submit work (`/submit`)**: Date/holiday validation, task ownership filtering, multi-file uploads (allowlisted safe extensions), and streaming storage.
- **All work (`/work`, `/work/<id>`)**: Filterable work log with safe Markdown/CSV/TXT previews, file downloads, and CEO approval/revision notes.
- **Tasks (`/tasks`)**: Status view across all 78 tasks in `data/tasks.csv`, computed from the latest submission per task.
- **Admin tools**: CSV export with formula-injection protection (`/export.csv`), idempotent work-pack import (`/import`), engine pause/resume (`/engine/toggle`), and team account management (`/admin/users`).
- **Team engine (`worker/engine.py`)**: Optional background worker using the Anthropic Messages API to draft `auto=yes` tasks and revise drafts based on CEO feedback.
- **Health check (`/health`)**: Verifies SQLite connectivity and persistent storage directories.

## Project Structure

```text
app/
  __init__.py        Flask app factory, security headers, logging, error handlers
  config.py          Environment configuration and startup validation
  db/                Thread-safe SQLite WAL connections, schema, parameterized queries
  security/          Password hashing, RBAC, rate limiting, CSRF, safe file handling
  services/          CSV loader, exporter, importer, Markdown renderer, engine status
  routes/            Blueprints (auth, portal, files, admin, health)
  templates/         Jinja2 HTML templates
  static/            External CSS and JS (strict CSP without unsafe-inline)
worker/              Background AI engine (worker/engine.py)
scripts/             Database initialization (init_db.py) and atomic backup (backup_db.py)
deploy/              VPS installer, systemd units, Caddyfile, backup script, deploy docs
tests/               Automated pytest test suite
data/                portal.db, team.csv, tasks.csv
uploads/             Uploaded deliverables grouped by task ID
import/              Work pack manifest and seed files
context/             Company context, roles, and skills for the team engine
```

## Local Setup

1. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\pip install -r requirements.txt
# macOS/Linux:
.venv/bin/pip install -r requirements.txt
```

2. Configure environment variables:

```bash
cp .env.example .env
```

In local development, `server.py` defaults `TW_ENV=development` and `TW_SESSION_COOKIE_SECURE=0` for `http://localhost`.

3. Create your initial CEO/admin account (minimum 8-character password; 12+ recommended for internet-facing deployments):

```bash
python scripts/init_db.py --create-admin --username ceo --display-name CEO
```

4. Start the portal (served via Waitress WSGI server):

- Windows: double-click `start.bat` or run `.venv\Scripts\python server.py`
- macOS/Linux: `./start.sh` or `.venv/bin/python server.py`

Open `http://localhost:8000` and sign in.

## Production Startup Command

On Linux / Render / Railway / VPS, run with Gunicorn (single worker process with 8 threads to match SQLite WAL safely):

```bash
gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 8 --timeout 120 wsgi:app
```

See [deploy/README-DEPLOY.md](deploy/README-DEPLOY.md) for Render, Railway, Ubuntu VPS, and Vercel evaluation details.

## Environment Variables

See [.env.example](.env.example) for the complete list. Key production requirements:

| Variable | Required in Prod | Description |
|---|---|---|
| `TW_ENV` | Yes (`production`) | Disables dev defaults and forbids debug mode (`TW_DEBUG=1` raises at startup) |
| `TW_SECRET_KEY` | Yes (min 32 chars) | Random secret key for signed session cookies and CSRF tokens |
| `TW_DATA_DIR` | Recommended | Persistent directory holding `portal.db`, `team.csv`, `tasks.csv` |
| `TW_UPLOAD_DIR` | Recommended | Persistent directory holding uploaded files |
| `TW_SESSION_COOKIE_SECURE` | Yes (`1` behind HTTPS) | Enforces `Secure` flag on session cookies |
| `TW_ADMIN_USERNAME` / `TW_ADMIN_PASSWORD` | First boot only | Optional env bootstrap if no admin user exists in `portal.db` |
| `ANTHROPIC_API_KEY` | Engine only | API key for `worker/engine.py` |

## Backups and Recovery

Create an atomic backup (uses SQLite `Connection.backup()` so live writes are safe):

```bash
python scripts/backup_db.py --dest ./backups
```

To restore from a `.tar.gz` backup:
1. Stop the web service and worker.
2. Extract `data/portal.db` and `uploads/` into your `TW_DATA_DIR` and `TW_UPLOAD_DIR`.
3. Run `python scripts/init_db.py` to verify schema/indexes, then restart the service.

## Running Tests

```bash
pip install -r requirements-dev.txt
pytest -v
```
