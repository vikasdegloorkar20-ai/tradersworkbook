"""Authenticated, traversal-safe file download and preview routes."""

from __future__ import annotations

import mimetypes
from pathlib import Path

from flask import Blueprint, abort, current_app, g, send_file

from app.config import INLINE_TYPES, TEXT_TYPES
from app.db.connection import db_connection
from app.db.repositories import get_file_with_submission
from app.security.auth import can_access_submission, login_required
from app.security.files import resolve_safe_upload_path

files_bp = Blueprint("files", __name__)


@files_bp.route("/file/<int:file_id>", methods=["GET"])
@login_required
def download_file(file_id: int):
    config = current_app.extensions["tw_config"]
    user = g.current_user

    with db_connection(config.db_path) as conn:
        row = get_file_with_submission(conn, file_id)

    if row is None:
        abort(404)
    if not can_access_submission(user, row["submission_employee"], config):
        abort(403)

    full_path = resolve_safe_upload_path(config.upload_dir, row["stored_path"])
    if full_path is None or not full_path.is_file():
        abort(404)

    ext = full_path.suffix.lower()
    if ext in TEXT_TYPES:
        ctype = "text/plain; charset=utf-8"
        is_inline = True
    elif ext in INLINE_TYPES:
        ctype = mimetypes.guess_type(str(full_path))[0] or "application/octet-stream"
        is_inline = True
    else:
        ctype = "application/octet-stream"
        is_inline = False

    return send_file(
        full_path,
        mimetype=ctype,
        as_attachment=not is_inline,
        download_name=row["original_name"],
        conditional=True,
        max_age=0,
    )
