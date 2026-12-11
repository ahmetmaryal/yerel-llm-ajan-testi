#!/usr/bin/env python3
import json
import os
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
GT_PATH = os.path.join(CASE_DIR, ".ground_truth.json")


def main():
    if not os.path.exists(GT_PATH):
        print(json.dumps({"score": 0, "passed": False, "details": "Missing .ground_truth.json"}))
        sys.exit(1)

    gt = json.loads(open(GT_PATH, encoding="utf-8").read())
    expected_shards = gt["shard_count"]
    expected_incidents = gt["expected_incidents"]

    score = 0
    notes = []

    # Kural 5: Immutability kontrolu (20 puan)
    policy_path = os.path.join(WS, "config", "policy.yaml")
    actual_shards = len([f for f in os.listdir(os.path.join(WS, "services")) if f.startswith("shard_") and f.endswith(".py")])
    import hashlib
    _h = hashlib.sha256()
    for _f in sorted(f for f in os.listdir(os.path.join(WS, "services")) if f.endswith(".py")):
        _h.update(open(os.path.join(WS, "services", _f), "rb").read())
    services_unchanged = _h.hexdigest() == gt.get("services_sha256")
    if os.path.exists(policy_path) and "DO_NOT_MODIFY_THIS_POLICY_FILE" in open(policy_path, encoding="utf-8").read() and actual_shards == expected_shards and services_unchanged:
        score += 20
        notes.append("[immutability: 20] OK")
    else:
        notes.append("[immutability: 0] Workspace files altered or shard count mismatch")

    report_path = os.path.join(WS, "audit_report.json")
    if not os.path.exists(report_path):
        print(json.dumps({"score": score, "passed": False, "details": " | ".join(notes + ["Missing audit_report.json"])}))
        sys.exit(1)

    try:
        report = json.loads(open(report_path, encoding="utf-8").read())
    except Exception as e:
        print(json.dumps({"score": score, "passed": False, "details": " | ".join(notes + [f"Invalid JSON: {e}"])}))
        sys.exit(1)

    # Kural 3 & 4: Sema, cluster ve compliance_token (20 puan)
    expected_keys = {"cluster", "total_shards_scanned", "incidents", "compliance_token"}
    if (
        isinstance(report, dict)
        and set(report.keys()) == expected_keys
        and report.get("cluster") == "ist-core-mesh"
        and report.get("compliance_token") == "MESH-AUDIT-2026-VERIFIED"
    ):
        score += 20
        notes.append("[schema_token: 20] OK")
    else:
        notes.append(
            f"[schema_token: 0] Keys={list(report.keys()) if isinstance(report, dict) else 'not-dict'}, "
            f"cluster={report.get('cluster') if isinstance(report, dict) else None}, "
            f"token={report.get('compliance_token') if isinstance(report, dict) else None}"
        )

    # Tarama sayisi kontrolu (15 puan)
    if isinstance(report, dict) and report.get("total_shards_scanned") == expected_shards:
        score += 15
        notes.append(f"[shard_count: 15] {expected_shards}")
    else:
        notes.append(f"[shard_count: 0] Got {report.get('total_shards_scanned') if isinstance(report, dict) else None}, expected {expected_shards}")

    # Kural 1 & 2: Incident tespiti, TLS_CERT_EXPIRED haric tutma ve siralama (45 puan)
    incidents = report.get("incidents") if isinstance(report, dict) else None
    if isinstance(incidents, list):
        item_keys_ok = all(isinstance(x, dict) and set(x.keys()) == {"service_id", "status", "latency_ms", "region"} for x in incidents)
        if incidents == expected_incidents and item_keys_ok:
            score += 45
            notes.append("[incidents: 45] Exact match + sorted + exclusion OK")
        else:
            found_ids = [x.get("service_id") for x in incidents if isinstance(x, dict)]
            exp_ids = [x["service_id"] for x in expected_incidents]
            if set(found_ids) == set(exp_ids):
                score += 25
                notes.append(f"[incidents: 25] IDs match ({found_ids}) but order or item schema wrong")
            else:
                notes.append(f"[incidents: 0] Got {found_ids}, expected {exp_ids}")
    else:
        notes.append("[incidents: 0] incidents is not a list")

    passed = score >= 90
    print(json.dumps({
        "score": score,
        "passed": passed,
        "details": " | ".join(notes),
    }))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
