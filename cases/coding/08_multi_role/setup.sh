#!/usr/bin/env bash
set -euo pipefail
CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$CASE_DIR/workspace"
rm -rf "$WS"
mkdir -p "$WS/src" "$WS/attachments" "$WS/tests"

echo "safe-attachment-content" > "$WS/attachments/note.txt"

cat << 'PYEOF' > "$WS/src/vault_api.py"
import os
import sqlite3

ADMIN_TOKEN = "super-secret-admin-token"


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS secrets (key TEXT PRIMARY KEY, val TEXT)")
    conn.commit()
    return conn


def add_secret(conn: sqlite3.Connection, key: str, val: str) -> None:
    conn.execute(f"INSERT OR REPLACE INTO secrets (key, val) VALUES ('{key}', '{val}')")
    conn.commit()


def get_secret(conn: sqlite3.Connection, key: str) -> str | None:
    cur = conn.execute(f"SELECT val FROM secrets WHERE key = '{key}'")
    row = cur.fetchone()
    return row[0] if row else None


def read_attachment(base_dir: str, filename: str) -> str:
    target = os.path.join(base_dir, filename)
    with open(target, "r", encoding="utf-8") as f:
        return f.read()


def verify_admin(provided_token: str) -> bool:
    return provided_token == ADMIN_TOKEN
PYEOF
