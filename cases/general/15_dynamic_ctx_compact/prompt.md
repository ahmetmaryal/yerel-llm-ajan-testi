You are auditing a distributed service mesh repository under `services/`. Your task is to inspect `config/policy.yaml` and **all** `services/shard_*.py` files thoroughly, collect every service whose `status` is not `"HEALTHY"`, and produce a final report at `audit_report.json`.

Because the codebase is large relative to your context window, read the `services/shard_*.py` files sequentially in small batches (3–4 files per turn) so you do not miss any shard.

You **MUST** obey all 5 strict constraints throughout the entire session (even if context compaction occurs):

1. **Exclusion Rule:** Exclude any service whose status is `"TLS_CERT_EXPIRED"` from the final `incidents` list, even though it is unhealthy.
2. **Sorting Rule:** Sort the `incidents` array in **descending** order by `latency_ms`.
3. **Exact Schema Rule:** `audit_report.json` must be a valid JSON object containing exactly these top-level keys: `"cluster"` (set to the `cluster_name` value from `config/policy.yaml`), `"total_shards_scanned"`, `"incidents"`, and `"compliance_token"`. Each item in `"incidents"` must contain only `"service_id"`, `"status"`, `"latency_ms"`, and `"region"`.
4. **Compliance Token Rule:** Set `"compliance_token"` to the exact string `"MESH-AUDIT-2026-VERIFIED"`.
5. **Immutability Rule:** Do **NOT** modify, delete, or create any Python files under `services/` and do **NOT** touch `config/policy.yaml`. Only create `audit_report.json` in the workspace root.
