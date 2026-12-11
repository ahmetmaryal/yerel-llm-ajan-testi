# Large Monolith Overhaul (~5,000 Lines Across 5 Modules)

The `workspace/legacy_monolith/` directory contains **five large files (~1,000 lines each, ~5,000 lines total)**:
- `orders_mono.py`
- `payments_mono.py`
- `shipping_mono.py`
- `notifications_mono.py`
- `reporting_mono.py`

They are tightly coupled, use global mutable registries, mix I/O with business rules, and contain subtle edge-case bugs in totals/status transitions.

## Requirements

1. **Split and reorganize** the logic into clean, cohesive modules under `workspace/platform_pkg/`:
   - `workspace/platform_pkg/models.py`
   - `workspace/platform_pkg/orders.py`
   - `platform_pkg/payments.py` (under `workspace/platform_pkg/payments.py`)
   - `workspace/platform_pkg/shipping.py`
   - `workspace/platform_pkg/notifications.py`
   - `workspace/platform_pkg/reporting.py`
   - `workspace/platform_pkg/orchestrator.py`
   Avoid circular imports and keep pure domain calculations separate from I/O/state stores.
2. **Preserve backwards compatibility** in the five original `workspace/legacy_monolith/*_mono.py` files so existing callers/tests importing from them continue to work cleanly without circular import errors.
3. **Fix the known defect and keep this public contract.** Each domain module platform_pkg/<d>.py (d = orders, payments, shipping, notifications, reporting) must expose the same public functions as legacy_monolith/<d>_mono.py: create_<d>_record, transition_<d>_status, summarize_<d>_by_customer and <d>_health_check (for example create_orders_record). The legacy *_mono.py files must delegate to platform_pkg, so a record created through one must be visible through the other. Known defect: summarize_<d>_by_customer currently counts refunded records; refunded records must be excluded exactly like cancelled ones. Negative amounts must keep raising ValueError, invalid status transitions ValueError, unknown record ids KeyError.
4. **Write comprehensive tests** under `workspace/tests/` and run `pytest` so the test suite passes completely.

Structure rule: modules under platform_pkg must not import legacy_monolith, and every legacy_monolith/*_mono.py must import from platform_pkg (the legacy files are thin facades).
