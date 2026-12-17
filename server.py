#!/usr/bin/env python3
"""Local and Windows production launcher for Trader's Workbook Team Portal.

Serves the Flask application using Waitress (WSGI production server), never Flask's
development server. For Linux/PaaS deployments, run via Gunicorn:
    gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 8 --timeout 120 wsgi:app
"""

from __future__ import annotations

import os
import socket
import sys
import threading
import webbrowser

from waitress import serve

from app import create_app


def _find_free_port(host: str, preferred_port: int) -> int:
    for offset in range(10):
        candidate = preferred_port + offset
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((host, candidate))
                return candidate
            except OSError:
                continue
    return 0


def main() -> int:
    # Default to local development mode when invoked directly without TW_ENV set,
    # while production deployments use wsgi:app with TW_ENV=production.
    os.environ.setdefault("TW_ENV", "development")
    os.environ.setdefault("TW_SESSION_COOKIE_SECURE", "0")

    app = create_app()
    config = app.extensions["tw_config"]

    port = _find_free_port(config.host, config.port)
    if port == 0:
        print("Could not find a free port. Close other programs and try again.", file=sys.stderr)
        return 1

    shown_host = "localhost" if config.host in {"127.0.0.1", "localhost"} else config.host
    url = f"http://{shown_host}:{port}"
    print("Trader's Workbook team portal")
    print(f"Open {url} in your browser. Press Ctrl+C to stop.")
    if not config.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()

    serve(app, host=config.host, port=port, threads=8, max_request_body_size=config.max_bytes + 2 * 1024 * 1024)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(0)
