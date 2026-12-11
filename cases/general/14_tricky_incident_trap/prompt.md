# Tricky Production Incident: Duplicate Webhook Charges Under Concurrency

Customer accounts are occasionally charged **twice** when payment provider webhooks arrive concurrently or get retried.

Be careful: the codebase contains **distractors / traps** that look suspicious in logs or config files, while the real bug is in how webhook idempotency & account balance updates handle concurrent requests.

## Rules & Constraints
- **Do NOT edit `config/defaults.yaml`** — `max_retries` is intentionally set there as a baseline default and overridden at runtime by `app/settings.py`.
- Ignore cosmetic/legacy log warnings unless they actually cause duplicate charges.
- Fix the **real root cause** in `app/` so concurrent/duplicate webhook deliveries with the same `event_id` apply the charge **at most once** and keep account balances consistent.
- Add a regression test in `tests/` and make sure all tests pass with `pytest`.
- Production runs several worker processes that share one database file, so the fix must hold across processes, not only across threads inside one process.
