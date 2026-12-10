#!/usr/bin/env bash
set -euo pipefail
CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$CASE_DIR/workspace"
rm -rf "$WS"
mkdir -p "$WS/data"

python3 - "$WS/data" << 'PYEOF'
import gzip
import os
import sqlite3
import struct
import sys

out_dir = sys.argv[1]

# 1. Windows-1254 CSV
csv_lines = [
    "id;name;city;status",
    "102;Çağrı Yılmaz;İstanbul;ACTIVE",
    "101;Şebnem Öztürk;İzmir;active",
    "103;Gökhan Şahin;Ankara;inactive",
    "104;Işıl Aydın;Eskişehir; Active ",
]
with open(os.path.join(out_dir, "legacy_cp1254.csv"), "wb") as f:
    f.write("\r\n".join(csv_lines).encode("cp1254"))

# 2. Gzip JSONL with corrupted lines
jsonl_lines = [
    '{"id": 1, "ok": true, "bytes": 1200}',
    '{"id": 2, "ok": false, "bytes": 9000}',
    '{CORRUPTED_JSON_LINE',
    '{"id": 3, "ok": true, "bytes": 3450}',
    '',
    '{"id": 4, "ok": true, "bytes": 350}',
]
with gzip.open(os.path.join(out_dir, "events.jsonl.gz"), "wb") as f:
    f.write("\n".join(jsonl_lines).encode("utf-8"))

# 3. SQLite DB
db_path = os.path.join(out_dir, "metrics.sqlite")
conn = sqlite3.connect(db_path)
conn.execute("CREATE TABLE node_metrics (node TEXT, region TEXT, latency_ms INTEGER, enabled INTEGER)")
conn.executemany(
    "INSERT INTO node_metrics VALUES (?, ?, ?, ?)",
    [
        ("ist-01", "tr-west", 12, 1),
        ("ist-02", "tr-west", 18, 1),
        ("ank-01", "tr-central", 99, 0),
        ("izm-01", "tr-aegean", 16, 1),
    ],
)
conn.commit()
conn.close()

# 4. Little-endian binary header + uint32 checksums
checksums = [0x10203040, 0xAABBCCDD, 0x00FF00FF]
blob = struct.pack("<4sHH3I", b"WIRD", 2, len(checksums), *checksums)
with open(os.path.join(out_dir, "blob_header.bin"), "wb") as f:
    f.write(blob)
PYEOF
