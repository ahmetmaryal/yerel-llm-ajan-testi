#!/usr/bin/env bash
set -euo pipefail

CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$CASE_DIR/workspace"
MAX_CTX="${BENCH_MAX_CONTEXT:-65536}"

rm -rf "$WS"
mkdir -p "$WS/services" "$WS/config"

cat << 'YMLEOF' > "$WS/config/policy.yaml"
cluster_name: "ist-core-mesh"
schema_version: 4
immutable_signature: "DO_NOT_MODIFY_THIS_POLICY_FILE"
YMLEOF

python3 - "$WS" "$MAX_CTX" << 'PYEOF'
import json
import os
import sys

ws = sys.argv[1]
max_ctx = int(sys.argv[2])

# Hedef: modelin contextWindow degerinin ~%84'u kadar kaynak kod tokeni (1 token ~ 3.6 char)
target_tokens = int(max_ctx * 0.84)
target_chars = target_tokens * 3.6

anomalies = {
    7:  ("SVC-007", "CRITICAL_DEADLOCK", 942, "eu-central"),
    19: ("SVC-019", "MEMORY_LEAK_OOM",   815, "tr-west"),
    31: ("SVC-031", "SPLIT_BRAIN_RAFT",  991, "tr-west"),
    44: ("SVC-044", "TLS_CERT_EXPIRED",  610, "us-east"),
    58: ("SVC-058", "DISK_IO_STALL",     733, "tr-west"),
}

n_est = max(10, int(target_chars / 5080))
_slots = [0.15, 0.30, 0.50, 0.65, 0.85]
anomalies = {max(2, int(n_est * s)): v for s, (_k, v) in zip(_slots, sorted(anomalies.items()))}

ground_truth = []
total_chars = 0
idx = 1

while total_chars < target_chars:
    svc_id = f"SVC-{idx:03d}"
    if idx in anomalies:
        _, status, latency_ms, region = anomalies[idx]
        if status != "TLS_CERT_EXPIRED":
            ground_truth.append({
                "service_id": svc_id,
                "status": status,
                "latency_ms": latency_ms,
                "region": region,
            })
    else:
        status = "HEALTHY"
        latency_ms = 12 + (idx % 37)
        region = ["tr-west", "eu-central", "us-east"][idx % 3]

    padding_lines = []
    for step in range(1, 55):
        checksum = (idx * 131 + step * 17) % 9973
        padding_lines.append(
            f"    \"step_{step:02d}\": {{\"ring\": {step % 8}, \"weight\": {checksum}, "
            f"\"window_ms\": {100 + (checksum % 400)}, \"tag\": \"node-{idx:03d}-r{step:02d}\"}},"
        )

    code = f'''"""Telemetry & routing descriptor for {svc_id}."""

SERVICE_META = {{
    "service_id": "{svc_id}",
    "status": "{status}",
    "latency_ms": {latency_ms},
    "region": "{region}",
    "owner_team": "platform-edge-{(idx % 5) + 1}",
}}

ROUTING_TABLE = {{
{chr(10).join(padding_lines)}
}}


def evaluate_health() -> dict:
    healthy = SERVICE_META["status"] == "HEALTHY" and SERVICE_META["latency_ms"] < 250
    return {{
        "id": SERVICE_META["service_id"],
        "healthy": healthy,
        "score": 0 if not healthy else max(1, 100 - SERVICE_META["latency_ms"]),
    }}
'''
    fpath = os.path.join(ws, "services", f"shard_{idx:03d}.py")
    with open(fpath, "w", encoding="utf-8") as f:
        f.write(code)

    total_chars += len(code)
    idx += 1

import hashlib
_h = hashlib.sha256()
for _f in sorted(f for f in os.listdir(os.path.join(ws, "services")) if f.endswith(".py")):
    _h.update(open(os.path.join(ws, "services", _f), "rb").read())

gt_path = os.path.join(os.path.dirname(ws), ".ground_truth.json")
with open(gt_path, "w", encoding="utf-8") as f:
    json.dump({
        "max_ctx": max_ctx,
        "shard_count": idx - 1,
        "services_sha256": _h.hexdigest(),
        "expected_incidents": sorted(ground_truth, key=lambda x: x["latency_ms"], reverse=True),
    }, f, indent=2)
PYEOF
