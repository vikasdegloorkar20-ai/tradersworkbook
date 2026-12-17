#!/usr/bin/env python3
"""Database initialization, migration, and user provisioning CLI."""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.config import load_config
from app.db.connection import db_connection, db_transaction
from app.db.repositories import create_user, get_user_by_username
from app.db.schema import init_db
from app.security.auth import hash_password, validate_password_strength
from app.services.csv_loader import load_portal_data, seed_portal_data
from app.services.importer import import_pack


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize portal database and manage users.")
    parser.add_argument("--create-admin", action="store_true", help="Create an admin (CEO) user.")
    parser.add_argument("--create-member", action="store_true", help="Create a team member user.")
    parser.add_argument("--username", help="Username for the new account.")
    parser.add_argument("--display-name", help="Display name (should match team.csv for members).")
    parser.add_argument("--password", help="Password (if omitted, prompts securely).")
    parser.add_argument("--import-pack", action="store_true", help="Also run import/manifest.csv.")
    args = parser.parse_args()

    config = load_config(require_secret=False)
    init_db(config.db_path, config.data_dir, config.upload_dir)
    seeded = seed_portal_data(config.data_dir, config.base_dir / "data")
    if seeded:
        print(f"Seeded reference files into {config.data_dir}: {', '.join(seeded)}")
    print(f"Database initialized/migrated at {config.db_path}")

    if args.import_pack:
        portal_data = load_portal_data(config.data_dir)
        added, skipped = import_pack(
            db_path=config.db_path,
            import_dir=config.import_dir,
            upload_dir=config.upload_dir,
            portal_data=portal_data,
        )
        print(f"Work pack import: added={added}, skipped={skipped}")

    if args.create_admin or args.create_member:
        role = "admin" if args.create_admin else "member"
        username = (args.username or input("Username: ")).strip()
        default_display = "CEO" if role == "admin" else username
        display_name = (args.display_name or input(f"Display name [{default_display}]: ") or default_display).strip()
        password = args.password
        if not password:
            pw1 = getpass.getpass("Password (min 8 chars): ")
            pw2 = getpass.getpass("Confirm password: ")
            if pw1 != pw2:
                print("Passwords do not match.", file=sys.stderr)
                return 1
            password = pw1

        err = validate_password_strength(password)
        if err:
            print(f"Error: {err}", file=sys.stderr)
            return 1

        with db_connection(config.db_path) as conn:
            if get_user_by_username(conn, username) is not None:
                print(f"User '{username}' already exists.", file=sys.stderr)
                return 1

        pw_hash = hash_password(password)
        with db_transaction(config.db_path) as conn:
            create_user(conn, username, display_name, role, pw_hash)
        print(f"Created {role} user '{username}' ({display_name}).")

    return 0


if __name__ == "__main__":
    sys.exit(main())
