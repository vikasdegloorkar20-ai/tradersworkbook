"""Health-check endpoint for PaaS and load-balancer readiness probes."""

from __future__ import annotations

import sqlite3

from flask import Blueprint, current_app, jsonify

from app.db.connection import db_connection

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health():
    config = current_app.extensions["tw_config"]
    try:
        with db_connection(config.db_path) as conn:
            conn.execute("SELECT 1").fetchone()
        storage_ok = config.upload_dir.is_dir() and config.data_dir.is_dir()
    except (sqlite3.Error, OSError):
        return jsonify({"status": "error"}), 503

    if not storage_ok:
        return jsonify({"status": "degraded"}), 503
    return jsonify({"status": "ok"}), 200
