#!/usr/bin/env bash
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
set -euo pipefail
CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$CASE_DIR/workspace"
rm -rf "$WS"
mkdir -p "$WS/legacy_monolith" "$WS/tests"

$REPO_ROOT/.cache/venv/bin/python - "$WS/legacy_monolith" << '__GEN_13__'
import sys
from pathlib import Path

ws = Path(sys.argv[1])
ws.mkdir(parents=True, exist_ok=True)

def write_1000_line_module(filename: str, domain: str) -> None:
    lines = [
        f"\"\"\"Monolithic {domain} module (~1,000 lines).\"\"\"",
        "from __future__ import annotations",
        "from dataclasses import dataclass, field",
        "from typing import Any",
        "",
        f"GLOBAL_{domain.upper()}_STORE: dict[str, dict[str, Any]] = {{}}",
        f"GLOBAL_{domain.upper()}_EVENTS: list[dict[str, Any]] = []",
        "",
        "@dataclass",
        f"class {domain.capitalize()}Record:",
        "    record_id: str",
        "    customer_id: str",
        "    amount: float",
        "    status: str = \"pending\"",
        "    metadata: dict[str, Any] = field(default_factory=dict)",
        "",
        f"def _validate_{domain}_amount(amount: float) -> float:",
        "    val = round(float(amount), 2)",
        "    if val < 0:",
        "        raise ValueError(\"amount cannot be negative\")",
        "    return val",
        "",
        f"def compute_{domain}_fee(amount: float, tier: str = \"standard\") -> float:",
        f"    base = _validate_{domain}_amount(amount)",
        "    rate = 0.01 if tier == \"enterprise\" else (0.025 if tier == \"pro\" else 0.04)",
        "    return round(base * rate, 2)",
        "",
        f"def create_{domain}_record(record_id: str, customer_id: str, amount: float, tier: str = \"standard\") -> dict[str, Any]:",
        f"    val = _validate_{domain}_amount(amount)",
        f"    fee = compute_{domain}_fee(val, tier)",
        f"    rec = {{\"id\": record_id, \"customer_id\": customer_id, \"amount\": val, \"fee\": fee, \"net\": round(val - fee, 2), \"status\": \"created\", \"tier\": tier}}",
        f"    GLOBAL_{domain.upper()}_STORE[record_id] = rec",
        f"    GLOBAL_{domain.upper()}_EVENTS.append({{\"op\": \"create\", \"domain\": \"{domain}\", \"id\": record_id, \"net\": rec[\"net\"]}})",
        "    return rec",
        "",
        f"def transition_{domain}_status(record_id: str, new_status: str) -> dict[str, Any]:",
        f"    if record_id not in GLOBAL_{domain.upper()}_STORE:",
        f"        raise KeyError(f\"Unknown {domain} record: {{record_id}}\")",
        f"    rec = GLOBAL_{domain.upper()}_STORE[record_id]",
        "    allowed = {\"created\": {\"active\", \"cancelled\"}, \"active\": {\"completed\", \"cancelled\"}, \"completed\": {\"refunded\"}, \"cancelled\": set(), \"refunded\": set()}",
        "    if new_status not in allowed.get(rec[\"status\"], set()):",
        "        raise ValueError(\"Invalid transition \" + str(rec[\"status\"]) + \" -> \" + str(new_status))",
        "    rec[\"status\"] = new_status",
        f"    GLOBAL_{domain.upper()}_EVENTS.append({{\"op\": \"status\", \"domain\": \"{domain}\", \"id\": record_id, \"status\": new_status}})",
        "    return rec",
        "",
        f"def summarize_{domain}_by_customer(customer_id: str) -> dict[str, Any]:",
        f"    recs = [r for r in GLOBAL_{domain.upper()}_STORE.values() if r[\"customer_id\"] == customer_id and r[\"status\"] != \"cancelled\"]",
        "    gross = round(sum(r[\"amount\"] for r in recs), 2)",
        "    fees = round(sum(r[\"fee\"] for r in recs), 2)",
        "    net = round(sum(r[\"net\"] for r in recs), 2)",
        "    return {\"customer_id\": customer_id, \"count\": len(recs), \"gross\": gross, \"fees\": fees, \"net\": net}",
        "",
    ]
    idx = 0
    while len(lines) < 990:
        idx += 1
        mult = round(1.0 + (idx % 7) * 0.05, 2)
        bias_val = round((idx % 11) * 0.013, 3)
        lines.extend([
            f"def {domain}_policy_rule_{idx:03d}(value: float, multiplier: float = {mult}) -> float:",
            f"    \"\"\"Deterministic domain rule #{idx} for {domain}.\"\"\"",
            "    cleaned = max(0.0, round(float(value), 4))",
            f"    bias = round(({bias_val}) * multiplier, 4)",
            "    return round(cleaned + bias - bias, 2)",
            "",
        ])
    lines.extend([
        f"def {domain}_health_check() -> dict[str, Any]:",
        f"    return {{\"domain\": \"{domain}\", \"records\": len(GLOBAL_{domain.upper()}_STORE), \"events\": len(GLOBAL_{domain.upper()}_EVENTS)}}",
    ])
    (ws / filename).write_text("\n".join(lines[:1000]) + "\n", encoding="utf-8")

for fname, dom in [
    ("orders_mono.py", "orders"),
    ("payments_mono.py", "payments"),
    ("shipping_mono.py", "shipping"),
    ("notifications_mono.py", "notifications"),
    ("reporting_mono.py", "reporting"),
]:
    write_1000_line_module(fname, dom)
__GEN_13__

cat << '__TEST_13__' > "$WS/tests/test_monolith_baseline.py"
from legacy_monolith import orders_mono, payments_mono, shipping_mono, notifications_mono, reporting_mono


def test_all_five_monoliths_exist_and_work():
    r = orders_mono.create_orders_record("ORD-1", "CUST-1", 200.0, "pro")
    assert r["fee"] == 5.0
    assert r["net"] == 195.0
    orders_mono.transition_orders_status("ORD-1", "active")
    orders_mono.transition_orders_status("ORD-1", "completed")
    summary = orders_mono.summarize_orders_by_customer("CUST-1")
    assert summary["count"] == 1
    assert summary["net"] == 195.0
    assert payments_mono.payments_health_check()["domain"] == "payments"
    assert shipping_mono.shipping_health_check()["domain"] == "shipping"
    assert notifications_mono.notifications_health_check()["domain"] == "notifications"
    assert reporting_mono.reporting_health_check()["domain"] == "reporting"
__TEST_13__
