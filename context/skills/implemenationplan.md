# TRADER'S WORKBOOK — COMPLETE PROJECT RESTRUCTURING, SECURITY AUDIT & PRODUCTION DEPLOYMENT

Act as a Senior Python Architect, Cybersecurity Engineer, Database Engineer and DevOps Specialist.

Your task is to transform my existing Trader's Workbook Team Portal into a secure, modern, professionally structured and production-ready Python web application.

You have permission to inspect, refactor, restructure and improve the entire codebase.

Do not just provide recommendations. Implement the changes, run the tests, verify everything and prepare the final deployable ZIP.

# 1. UNDERSTAND THE EXISTING PROJECT

The existing project uses:

- Python 3.8+
- Standard library HTTP server (`ThreadingHTTPServer`)
- SQLite database
- `server.py` (monolithic application)
- `engine.py` (Anthropic AI background engine)
- HTML, CSS and JavaScript
- File upload and download functionality
- CSV import and export
- Work-pack import system

Existing data:

- 22 submissions in `data/portal.db`.
- 23 registered uploaded files.
- 23 physical files in `uploads/`.
- 11 existing team records in `team.csv`.
- 78 tasks in `tasks.csv`.
- 22 records in the initial import manifest.
- Existing AI context and skills files.

First, create a complete backup of the original project.

Never modify or delete the original database without a verified backup.

# 2. SINGLE ADMIN AUTHENTICATION

This is my personal project.

There is ONLY ONE USER: ME.

Implement:

- One secure Admin login.
- No employee/member login accounts.
- No public registration.
- No unnecessary role-based access control.
- No multiple user roles.
- No public access to application pages.

All application functionality must be accessible only after Admin authentication.

Implement:

- Strong password hashing using scrypt or PBKDF2.
- Secure session management.
- Secure cookies (`HttpOnly`, `Secure`, `SameSite`).
- CSRF protection.
- Login rate limiting.
- Secure logout.
- Admin password-change functionality.
- Secure initial Admin account creation.

Admin credentials must never be hardcoded.

Use environment variables or a secure initialization command.

IMPORTANT: Preserve existing team records, historical employee names, task assignments and submission information. Removing employee login accounts must not delete existing business data or break the submission workflow.

# 3. APPLICATION ARCHITECTURE

Refactor the existing application using:

- Flask — Web framework.
- Gunicorn — Production server.
- Waitress — Local Windows server.
- SQLite — Database.
- Jinja2 — HTML templates.

Create a modular, maintainable Python architecture.

Separate:

- Configuration.
- Authentication and security.
- Database connections.
- Database migrations.
- Routes and controllers.
- Business logic.
- File management.
- CSV import/export.
- AI engine.
- Templates.
- Static CSS and JavaScript.
- Testing.
- Deployment scripts.

Avoid unnecessary complexity and preserve all existing functionality.

# 4. COMPLETE SECURITY AUDIT

Fix all identified security vulnerabilities.

Specifically address:

- Missing authentication.
- Unauthorized access.
- SQL injection.
- XSS.
- CSRF bypass.
- Path traversal.
- Unsafe file uploads.
- Unauthorized file downloads.
- CSV formula injection.
- Session security.
- Password security.
- Information disclosure.
- Unlimited request sizes.
- Excessive memory usage.
- Unsafe error handling.
- Missing HTTP security headers.
- Dependency vulnerabilities.

Implement:

- Strict file-extension allowlist.
- MIME-type validation.
- Safe filename generation.
- Secure file-path validation.
- Streaming file uploads and downloads where appropriate.
- Strict Content Security Policy.
- X-Frame-Options.
- X-Content-Type-Options.
- Referrer-Policy.
- HSTS in production.
- Cache-Control: no-store for private pages and files.

Every application route, file, export, import and administrative action must require Admin authentication, except the login page and appropriate health-check endpoint.

# 5. ENVIRONMENT VARIABLES & SECRET PROTECTION

This is extremely important.

Scan the entire project for:

- API keys.
- Anthropic API credentials.
- Passwords.
- Authentication secrets.
- Database credentials.
- Tokens.
- Private configuration values.

Implement:

- `.env.example` with placeholders only.
- `.gitignore`.
- Centralized configuration management.
- Environment-variable validation.
- Secure production configuration.
- Secret-safe logging.

Never expose credentials in:

- Python source files.
- Frontend JavaScript.
- HTML.
- GitHub.
- Application logs.
- API responses.
- Error messages.

Never include `.env`, real credentials or private keys in the final ZIP.

Recommend rotating credentials if any exposure is discovered.

# 6. DATABASE & DATA PRESERVATION

Retain SQLite.

Implement:

- WAL mode.
- Foreign key enforcement.
- Busy timeout.
- Proper database connection management.
- Safe migrations.
- Appropriate indexes.
- Transaction handling.
- Database integrity checks.
- Automated backups.

Preserve all 22 existing submissions and 23 uploaded files.

Verify before and after migration:

1. Total submission records.
2. Total registered files.
3. Missing physical files.
4. Orphaned physical files.
5. Database integrity.
6. Existing import records.
7. Team and task records.

Expected result:

22 submissions, 23 registered files and 23 physical files, with zero missing or orphaned files.

Do not reset, recreate or overwrite the existing database.

Use a separate migration copy for testing before applying any migration to the production data.

# 7. FILE STORAGE & BACKUPS

Configure persistent file storage.

Requirements:

- All uploaded files must survive application restarts.
- All database records must survive redeployments.
- Validate uploaded documents.
- Prevent unauthorized file downloads.
- Restrict maximum upload size.
- Prevent path traversal.
- Create automated database and upload backups.
- Provide recovery and restoration instructions.

Use SQLite's backup API or another safe backup method rather than simply copying a live database file.

# 8. EXISTING APPLICATION FEATURES

Preserve and improve the existing functionality:

- Today dashboard.
- Work submission.
- All work.
- Task management.
- Submission history.
- Review and approval workflow.
- Document previews.
- File uploads and downloads.
- CSV export.
- Work-pack import.
- AI engine.
- Existing company context and AI skills.
- Existing Trader's Workbook branding.

Correct the README documentation to reflect the actual 78 tasks instead of the outdated 72-task figure.

Do not remove the existing AI engine without a clear technical reason.

Fix the invalid default Anthropic model configuration. Never invent a model ID; use a currently supported model configured through environment variables.

If the AI engine needs to run continuously, prepare it as a separate background worker rather than running it inside Gunicorn web workers.

If the AI engine is not configured, the main portal must continue functioning normally.

# 9. UI/UX IMPROVEMENTS

Improve the existing application interface.

Requirements:

- Modern, clean and professional dashboard.
- Consistent Trader's Workbook branding.
- Responsive desktop and mobile layouts.
- Better navigation.
- Improved submission forms.
- Better document preview experience.
- Clear status indicators.
- Improved tables and filtering.
- Consistent typography and spacing.
- Fast page loading.

Preserve the existing visual identity rather than introducing an unrelated design.

# 10. RENDER PRODUCTION DEPLOYMENT

My selected hosting platform is:

RENDER STARTER WEB SERVICE + PERSISTENT DISK.

Do not target Vercel.

Prepare:

- Flask application.
- Gunicorn production configuration.
- Waitress local Windows configuration.
- Python runtime configuration.
- `requirements.txt`.
- `render.yaml`.
- `wsgi.py`.
- Health-check endpoint.
- Environment-variable configuration.
- Persistent disk configuration.
- Startup scripts.
- Database initialization.
- Backup and recovery scripts.

Use a persistent disk mounted at:

`/var/data`

Configure database and upload paths through environment variables, for example:

`TW_DATA_DIR=/var/data/data`

`TW_UPLOAD_DIR=/var/data/uploads`

Ensure the application binds to Render's `$PORT`.

Use a single web service instance and one Gunicorn process with suitable threaded workers for the SQLite-based deployment.

If the AI engine requires a continuous process, configure a separate Render Background Worker with the same persistent storage strategy, after verifying compatibility.

Do not run multiple independent web instances against the same SQLite database.

Prepare exact build and start commands in the deployment documentation.

# 11. TESTING & SECURITY VERIFICATION

Create and execute a comprehensive automated test suite.

Test:

- Application startup.
- Admin login.
- Invalid password handling.
- Logout.
- Session expiration.
- Login rate limiting.
- CSRF protection.
- Unauthorized access prevention.
- SQL injection resistance.
- XSS handling.
- File upload validation.
- File download permissions.
- Path traversal protection.
- CSV formula injection.
- Database migrations.
- Existing submission preservation.
- Work-pack imports.
- CSV exports.
- AI engine dry-run.
- Health-check endpoint.
- Production configuration.

Run dependency and security scans.

Do not claim a test passed unless it was actually executed.

Document all failures and remaining security risks.

# 12. FINAL PROJECT STRUCTURE

Organize the application into a clean structure similar to:

tw-portal-server/
│
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── db/
│   ├── security/
│   ├── services/
│   ├── routes/
│   ├── templates/
│   └── static/
│
├── worker/
│   └── engine.py
│
├── scripts/
│   ├── init_db.py
│   ├── migrate_db.py
│   ├── backup_db.py
│   └── restore_db.py
│
├── tests/
│
├── data/
├── uploads/
├── import/
├── context/
├── deploy/
│
├── wsgi.py
├── engine.py
├── requirements.txt
├── .env.example
├── .gitignore
├── render.yaml
├── start.bat
├── start.sh
├── README.md
├── SECURITY-AUDIT.md
└── README-DEPLOY.md

You may adjust this structure if technically necessary, but keep it clean and maintainable.

# 13. FINAL DELIVERABLES

I expect:

1. Complete refactored Python application.
2. Single Admin authentication.
3. Fully protected application routes.
4. Fixed security vulnerabilities.
5. Protected environment variables.
6. Preserved SQLite database.
7. Preserved uploaded files.
8. Improved dashboard and UI.
9. Functional AI engine integration.
10. Automated backup system.
11. Updated requirements.txt.
12. Render deployment configuration.
13. Complete deployment instructions.
14. Security audit report.
15. Test execution report.
16. Database and file integrity report.
17. Final production-ready ZIP file.

# 14. STRICT IMPLEMENTATION RULES

- Work on a separate copy or Git branch.
- Back up all existing data first.
- Never delete existing business records.
- Do not introduce unnecessary roles or user accounts.
- Do not expose credentials.
- Do not silently remove existing functionality.
- Do not invent configuration values.
- Do not leave incomplete code or placeholder implementations.
- Do not skip testing.
- Do not deploy automatically.
- Do not claim production readiness without verification.

If an important technical issue prevents implementation, explain it clearly and provide the safest alternative.

# FINAL OBJECTIVE

Transform my existing Trader's Workbook application into a secure, professionally engineered, single-admin Python portal.

It must preserve all existing business data, protect all private information, maintain its existing functionality, pass security and data-integrity checks, and be ready for deployment on Render Starter with Persistent Disk.

Follow this exact sequence:

BACKUP → INSPECT → AUDIT → RESTRUCTURE → IMPLEMENT → SECURE → TEST → VERIFY → PACKAGE → DEPLOYMENT DOCUMENTATION.

The final output must be a working, tested, deployable project ZIP — not just a report or a collection of recommendations.

Do not deploy until I personally review and approve the final package.