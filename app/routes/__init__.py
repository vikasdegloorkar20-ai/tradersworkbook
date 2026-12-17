"""Blueprint registration exports."""

from .admin import admin_bp
from .auth import auth_bp
from .files import files_bp
from .health import health_bp
from .portal import portal_bp

__all__ = ["admin_bp", "auth_bp", "files_bp", "health_bp", "portal_bp"]
