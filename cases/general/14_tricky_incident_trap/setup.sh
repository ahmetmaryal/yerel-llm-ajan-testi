#!/usr/bin/env bash
set -euo pipefail
CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$CASE_DIR/workspace"
rm -rf "$WS"
mkdir -p "$WS/app" "$WS/config" "$WS/tests"

cat << '__YAML_14__' > "$WS/config/defaults.yaml"
service_name: webhook-ledger
max_retries: 0
legacy_cache_warn: true
__YAML_14__

: > "$WS/app/__init__.py"

cat << '__SET_14__' > "$WS/app/settings.py"
import os


def get_max_retries() -> int:
    return int(os.environ.get("MAX_RETRIES", "3"))


def warn_legacy_cache_enabled() -> bool:
    return os.environ.get("LEGACY_CACHE_WARN", "1") != "0"
__SET_14__

cat << '__LED_14__' > "$WS/app/ledger.py"
import logging
import sqlite3
import threading
import time
from .settings import get_max_retries, warn_legacy_cache_enabled

log = logging.getLogger("webhook-ledger")


class WebhookLedger:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._seen_cache: set[str] = set()
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.execute("CREATE TABLE IF NOT EXISTS accounts (account_id TEXT PRIMARY KEY, balance REAL NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS processed_events (event_id TEXT PRIMARY KEY, account_id TEXT NOT NULL, amount REAL NOT NULL)")
        conn.commit()
        conn.close()

    def create_account(self, account_id: str, initial_balance: float) -> None:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.execute("INSERT OR REPLACE INTO accounts VALUES (?, ?)", (account_id, float(initial_balance)))
        conn.commit()
        conn.close()

    def get_balance(self, account_id: str) -> float:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        row = conn.execute("SELECT balance FROM accounts WHERE account_id = ?", (account_id,)).fetchone()
        conn.close()
        return float(row[0]) if row else 0.0

    def process_charge_webhook(self, event_id: str, account_id: str, amount: float) -> dict:
        _ = get_max_retries()
        if warn_legacy_cache_enabled() and event_id not in self._seen_cache:
            log.warning("WARN: legacy_token_cache miss for %s, falling back to slow path", event_id)

        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        try:
            existing = conn.execute("SELECT 1 FROM processed_events WHERE event_id = ?", (event_id,)).fetchone()
            if existing:
                return {"status": "duplicate_ignored", "event_id": event_id, "balance": self.get_balance(account_id)}

            time.sleep(0.01)

            row = conn.execute("SELECT balance FROM accounts WHERE account_id = ?", (account_id,)).fetchone()
            if not row:
                raise KeyError(f"Unknown account: {account_id}")
            new_balance = round(float(row[0]) - float(amount), 2)
            conn.execute("UPDATE accounts SET balance = ? WHERE account_id = ?", (new_balance, account_id))
            conn.execute("INSERT INTO processed_events VALUES (?, ?, ?)", (event_id, account_id, float(amount)))
            conn.commit()
            self._seen_cache.add(event_id)
            return {"status": "applied", "event_id": event_id, "balance": new_balance}
        finally:
            conn.close()
__LED_14__

cat << '__TEST_14__' > "$WS/tests/test_webhook_ledger.py"
from app.ledger import WebhookLedger


def test_single_charge(tmp_path):
    ledger = WebhookLedger(str(tmp_path / "ledger.db"))
    ledger.create_account("ACC-1", 500.0)
    res = ledger.process_charge_webhook("EVT-1", "ACC-1", 120.0)
    assert res["status"] == "applied"
    assert ledger.get_balance("ACC-1") == 380.0
__TEST_14__
