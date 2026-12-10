#!/usr/bin/env bash
set -euo pipefail
CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$CASE_DIR/workspace"
rm -rf "$WS"
mkdir -p "$WS/src/billing" "$WS/tests"

touch "$WS/src/billing/__init__.py"

cat << 'PYEOF' > "$WS/src/billing/monolith.py"
import json
import sqlite3


class BillingEngine:
    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path)
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS invoices ("
            "invoice_id TEXT PRIMARY KEY, customer_tier TEXT, items_json TEXT, "
            "subtotal REAL, discount REAL, tax REAL, total REAL)"
        )
        self.conn.commit()

    def create_invoice(self, invoice_id: str, customer_tier: str, items: list[dict], tax_rate: float = 0.20) -> dict:
        subtotal = round(sum(int(i["qty"]) * float(i["unit_price"]) for i in items), 2)
        rate = 0.15 if customer_tier == "enterprise" else (0.05 if customer_tier == "pro" else 0.0)
        discount = round(subtotal * rate, 2)
        taxable = round(subtotal - discount, 2)
        tax = round(taxable * tax_rate, 2)
        total = round(taxable + tax, 2)
        self.conn.execute(
            "INSERT OR REPLACE INTO invoices VALUES (?, ?, ?, ?, ?, ?, ?)",
            (invoice_id, customer_tier, json.dumps(items), subtotal, discount, tax, total),
        )
        self.conn.commit()
        return {
            "invoice_id": invoice_id,
            "customer_tier": customer_tier,
            "items": items,
            "subtotal": subtotal,
            "discount": discount,
            "tax": tax,
            "total": total,
        }

    def fetch_invoice(self, invoice_id: str) -> dict | None:
        row = self.conn.execute(
            "SELECT invoice_id, customer_tier, items_json, subtotal, discount, tax, total "
            "FROM invoices WHERE invoice_id = ?",
            (invoice_id,),
        ).fetchone()
        if not row:
            return None
        return {
            "invoice_id": row[0],
            "customer_tier": row[1],
            "items": json.loads(row[2]),
            "subtotal": row[3],
            "discount": row[4],
            "tax": row[5],
            "total": row[6],
        }
PYEOF

cat << 'PYEOF' > "$WS/tests/test_billing.py"
from src.billing.monolith import BillingEngine


def test_billing_facade_compatibility(tmp_path):
    engine = BillingEngine(str(tmp_path / "bill.db"))
    inv = engine.create_invoice(
        "INV-100",
        "enterprise",
        [{"sku": "GPU-NODE", "qty": 2, "unit_price": 500.0}],
    )
    assert inv["subtotal"] == 1000.0
    assert inv["discount"] == 150.0
    assert inv["tax"] == 170.0
    assert inv["total"] == 1020.0

    loaded = engine.fetch_invoice("INV-100")
    assert loaded is not None
    assert loaded["total"] == 1020.0
    assert engine.fetch_invoice("MISSING") is None
PYEOF
