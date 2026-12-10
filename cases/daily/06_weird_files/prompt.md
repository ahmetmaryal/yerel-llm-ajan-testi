The workspace `data/` directory contains four non-standard files that must be parsed and merged into `normalized_inventory.json`:

1. `data/legacy_cp1254.csv`: Windows-1254 (cp1254) encoded, semicolon-separated (`;`) file with columns `id;name;city;status`. Keep only rows where `status` (trimmed, case-insensitive) is `active`, preserving Turkish UTF-8 characters (`ı, ğ, ü, ş, ö, ç`).
2. `data/events.jsonl.gz`: Gzip-compressed JSONL file. Some lines are corrupted/invalid JSON and must be skipped. From valid JSON objects, sum `bytes` for events where `ok` is `true`.
3. `data/metrics.sqlite`: SQLite database with table `node_metrics(node TEXT, region TEXT, latency_ms INTEGER, enabled INTEGER)`. Compute the average `latency_ms` (rounded to 2 decimal places) across rows where `enabled = 1`.
4. `data/blob_header.bin`: Little-endian binary structure:
   - bytes 0..4: ASCII magic (`WIRD`)
   - bytes 4..6: uint16 `version`
   - bytes 6..8: uint16 `count`
   - remaining bytes: `count` uint32 values (`checksums`)

Write `parse_weird.py` in the workspace and run it to create `normalized_inventory.json` with keys:
- `active_users`: sorted list of objects `{"id": int, "name": str, "city": str}` sorted by `id`
- `valid_ok_bytes`: integer sum from `events.jsonl.gz`
- `avg_enabled_latency_ms`: float rounded to 2 decimals
- `binary_header`: `{"magic": str, "version": int, "checksums": list[int]}`
