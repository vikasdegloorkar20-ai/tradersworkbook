"""WSGI entry point for production servers (Gunicorn / Waitress)."""

from app import create_app

application = create_app()
app = application
