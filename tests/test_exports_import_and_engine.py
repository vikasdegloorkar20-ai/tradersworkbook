"""Tests for CSV formula injection protection, idempotent imports, backups, and engine."""

from __future__ import annotations

import datetime as dt
import tarfile

from app.db.connection import db_connection, db_transaction
from app.db.repositories import create_submission
from app.services.exporter import export_submissions_csv, sanitize_csv_cell
from app.services.importer import import_pack
from scripts.backup_db import create_backup
from tests.conftest import login_as
from worker.engine import run_cycle


def test_csv_formula_injection_neutralized(app_instance, client):
    cfg = app_instance.extensions["tw_config"]
    with db_transaction(cfg.db_path) as conn:
        create_submission(
            conn,
            work_date=dt.date.today().isoformat(),
            employee="Aarav Mehta",
            task_id="TW-015",
            summary="=CMD|'/C calc'!A0",
            status="In Progress",
            blockers="+1+1",
            next_step="@SUM(1,2)",
        )

    login_as(client, "ceo", "StrongCeoPassword!2026")
    resp = client.get("/export.csv")
    assert resp.status_code == 200
    text = resp.data.decode("utf-8-sig")
    assert "'=CMD|'/C calc'!A0" in text
    assert "'+1+1" in text
    assert "'@SUM(1,2)" in text
    assert sanitize_csv_cell("-2+3") == "'-2+3"


def test_work_pack_import_is_idempotent(app_instance):
    cfg = app_instance.extensions["tw_config"]
    pdata = app_instance.extensions["portal_data"]
    added, skipped = import_pack(
        db_path=cfg.db_path,
        import_dir=cfg.import_dir,
        upload_dir=cfg.upload_dir,
        portal_data=pdata,
    )
    assert added == 0
    assert skipped == 22


def test_engine_dry_run_selects_auto_tasks(app_instance):
    cfg = app_instance.extensions["tw_config"]
    pdata = app_instance.extensions["portal_data"]
    actions = run_cycle(cfg, pdata, dry=True)
    assert len(actions) > 0
    assert all(a["dry"] is True for a in actions)


def test_backup_script_creates_valid_archive(monkeypatch, isolated_env, tmp_path):
    for k, v in isolated_env.items():
        monkeypatch.setenv(k, str(v))
    out_dir = tmp_path / "backups"
    archive = create_backup(out_dir, keep_days=14)
    assert archive.is_file()
    with tarfile.open(archive, "r:gz") as tar:
        names = tar.getnames()
    assert any(n.endswith("data/portal.db") for n in names)
    assert any(n.startswith("uploads") for n in names)
