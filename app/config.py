"""Application configuration and environment validation."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

STATUSES = (
    "Not Started",
    "In Progress",
    "Waiting for Information",
    "Waiting for CEO Approval",
    "Blocked",
    "Completed",
)

REVIEWS = ("Pending review", "Approved", "Changes requested")
INLINE_TYPES = frozenset({".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp"})
TEXT_TYPES = frozenset({".md", ".txt", ".csv"})

DEFAULT_ALLOWED_EXTENSIONS = (
    ".md,.txt,.csv,.pdf,.png,.jpg,.jpeg,.gif,.webp,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.zip"
)

PLACEHOLDER_SECRETS = frozenset(
    {
        "",
        "changeme",
        "secret",
        "dev-secret",
        "replace-with-a-64-char-random-hex-secret",
        "change-this-strong-password-min-12-chars",
    }
)


def _env_bool(env: Mapping[str, str], key: str, default: bool = False) -> bool:
    raw = env.get(key)
    if raw is None or raw == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(env: Mapping[str, str], key: str, default: int, minimum: int = 0) -> int:
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    try:
        val = int(raw.strip())
    except ValueError as exc:
        raise ValueError(f"Environment variable {key} must be an integer, got {raw!r}.") from exc
    if val < minimum:
        raise ValueError(f"Environment variable {key} must be >= {minimum}, got {val}.")
    return val


def _env_float(env: Mapping[str, str], key: str, default: float, minimum: float = 0.1) -> float:
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    try:
        val = float(raw.strip())
    except ValueError as exc:
        raise ValueError(f"Environment variable {key} must be a number, got {raw!r}.") from exc
    if val < minimum:
        raise ValueError(f"Environment variable {key} must be >= {minimum}, got {val}.")
    return val


def _resolve_path(raw: str | None, default: Path) -> Path:
    if not raw or not raw.strip():
        return default.resolve()
    p = Path(raw.strip())
    if not p.is_absolute():
        p = BASE_DIR / p
    return p.resolve()


def _parse_extensions(raw: str | None) -> frozenset[str]:
    text = raw if raw is not None and raw.strip() else DEFAULT_ALLOWED_EXTENSIONS
    exts = set()
    for part in text.split(","):
        item = part.strip().lower()
        if not item:
            continue
        if not item.startswith("."):
            item = "." + item
        exts.add(item)
    return frozenset(exts)


def _get_or_create_dev_secret(data_dir: Path) -> str:
    """Persist a random secret key locally in development mode only."""
    data_dir.mkdir(parents=True, exist_ok=True)
    secret_file = data_dir / ".local_secret"
    if secret_file.is_file():
        existing = secret_file.read_text(encoding="utf-8").strip()
        if len(existing) >= 32:
            return existing
    generated = secrets.token_hex(32)
    secret_file.write_text(generated, encoding="utf-8")
    try:
        os.chmod(secret_file, 0o600)
    except OSError:
        pass
    return generated


@dataclass(frozen=True)
class AppConfig:
    """Validated runtime configuration for the portal web app and worker."""

    base_dir: Path
    data_dir: Path
    upload_dir: Path
    import_dir: Path
    context_dir: Path
    db_path: Path
    stop_file: Path

    env: str
    debug: bool
    testing: bool
    host: str
    port: int
    no_browser: bool
    scope_label: str

    secret_key: str
    session_cookie_secure: bool
    trust_proxy: bool
    session_hours: int
    login_max_attempts: int
    login_window_seconds: int

    max_mb: int
    max_bytes: int
    allow_weekends: bool
    allowed_extensions: frozenset[str]
    members_see_all_work: bool

    admin_username: str
    admin_display_name: str
    admin_password: str

    anthropic_api_key: str
    api_url: str
    model: str
    engine_interval_min: float
    work_start: int
    work_end: int
    max_tasks_per_day: int
    max_per_cycle: int
    daily_token_cap: int
    max_output_tokens: int
    ignore_hours: bool
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_production(self) -> bool:
        return self.env == "production" and not self.testing


def load_config(
    overrides: Mapping[str, Any] | None = None,
    load_env_file: bool = True,
    *,
    require_secret: bool = True,
) -> AppConfig:
    """Load and validate configuration from environment variables and optional overrides."""
    if load_env_file:
        load_dotenv(BASE_DIR / ".env", override=False)

    env: dict[str, str] = dict(os.environ)
    if overrides:
        for k, v in overrides.items():
            if v is not None:
                env[str(k)] = str(v)

    app_env = env.get("TW_ENV", "production").strip().lower() or "production"
    if app_env not in {"production", "development", "testing"}:
        raise ValueError(f"TW_ENV must be production, development, or testing; got {app_env!r}.")

    testing = _env_bool(env, "TW_TESTING", app_env == "testing")
    debug = _env_bool(env, "TW_DEBUG", False)
    if app_env == "production" and not testing and debug:
        raise RuntimeError("TW_DEBUG=1 is forbidden when TW_ENV=production.")

    data_dir = _resolve_path(env.get("TW_DATA_DIR"), BASE_DIR / "data")
    upload_dir = _resolve_path(env.get("TW_UPLOAD_DIR"), BASE_DIR / "uploads")
    import_dir = _resolve_path(env.get("TW_IMPORT_DIR"), BASE_DIR / "import")
    context_dir = _resolve_path(env.get("TW_CONTEXT_DIR"), BASE_DIR / "context")
    db_path = _resolve_path(env.get("TW_DB_PATH"), data_dir / "portal.db")
    stop_file = data_dir / "STOP"

    secret_key = (env.get("TW_SECRET_KEY") or "").strip()
    if app_env == "production" and not testing and require_secret:
        if secret_key.lower() in PLACEHOLDER_SECRETS or len(secret_key) < 32:
            raise RuntimeError(
                "TW_SECRET_KEY must be set to a random secret of at least 32 characters in production. "
                "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
            )
    elif not secret_key or secret_key.lower() in PLACEHOLDER_SECRETS:
        secret_key = secrets.token_hex(32) if (testing or not require_secret) else _get_or_create_dev_secret(data_dir)

    host = (env.get("TW_HOST") or "127.0.0.1").strip()
    # PaaS hosts (Render, Railway) inject PORT; fall back to TW_PORT.
    port_raw = env.get("PORT") or env.get("TW_PORT")
    port = int(port_raw) if port_raw and port_raw.strip().isdigit() else 8000
    if not (1 <= port <= 65535):
        raise ValueError(f"Port must be between 1 and 65535, got {port}.")

    max_mb = _env_int(env, "TW_MAX_MB", 100, minimum=1)
    default_secure = app_env == "production" and not testing
    session_cookie_secure = _env_bool(env, "TW_SESSION_COOKIE_SECURE", default_secure)
    trust_proxy = _env_bool(env, "TW_TRUST_PROXY", app_env == "production")

    scope_label = (env.get("TW_SCOPE_LABEL") or "").strip()
    if not scope_label:
        scope_label = (
            "Runs on this computer only"
            if host in {"127.0.0.1", "localhost"} and app_env != "production"
            else "Private. Login required."
        )

    return AppConfig(
        base_dir=BASE_DIR,
        data_dir=data_dir,
        upload_dir=upload_dir,
        import_dir=import_dir,
        context_dir=context_dir,
        db_path=db_path,
        stop_file=stop_file,
        env=app_env,
        debug=debug,
        testing=testing,
        host=host,
        port=port,
        no_browser=_env_bool(env, "TW_NO_BROWSER", app_env == "production"),
        scope_label=scope_label,
        secret_key=secret_key,
        session_cookie_secure=session_cookie_secure,
        trust_proxy=trust_proxy,
        session_hours=_env_int(env, "TW_SESSION_HOURS", 12, minimum=1),
        login_max_attempts=_env_int(env, "TW_LOGIN_MAX_ATTEMPTS", 10, minimum=1),
        login_window_seconds=_env_int(env, "TW_LOGIN_WINDOW_SECONDS", 300, minimum=10),
        max_mb=max_mb,
        max_bytes=max_mb * 1024 * 1024,
        allow_weekends=_env_bool(env, "TW_ALLOW_WEEKENDS", False),
        allowed_extensions=_parse_extensions(env.get("TW_ALLOWED_EXTENSIONS")),
        members_see_all_work=_env_bool(env, "TW_MEMBERS_SEE_ALL_WORK", True),
        admin_username=(env.get("TW_ADMIN_USERNAME") or "").strip(),
        admin_display_name=(env.get("TW_ADMIN_DISPLAY_NAME") or "CEO").strip() or "CEO",
        admin_password=env.get("TW_ADMIN_PASSWORD") or "",
        anthropic_api_key=(env.get("ANTHROPIC_API_KEY") or "").strip(),
        api_url=(env.get("TW_API_URL") or "https://api.anthropic.com/v1/messages").strip(),
        model=(env.get("TW_MODEL") or "claude-sonnet-4-20250514").strip(),
        engine_interval_min=_env_float(env, "TW_ENGINE_INTERVAL_MIN", 30.0, minimum=0.5),
        work_start=_env_int(env, "TW_WORK_START", 9, minimum=0),
        work_end=_env_int(env, "TW_WORK_END", 18, minimum=1),
        max_tasks_per_day=_env_int(env, "TW_MAX_TASKS_PER_DAY", 6, minimum=1),
        max_per_cycle=_env_int(env, "TW_MAX_PER_CYCLE", 2, minimum=1),
        daily_token_cap=_env_int(env, "TW_DAILY_TOKEN_CAP", 150000, minimum=1000),
        max_output_tokens=_env_int(env, "TW_MAX_OUTPUT_TOKENS", 3500, minimum=100),
        ignore_hours=_env_bool(env, "TW_IGNORE_HOURS", False),
    )
