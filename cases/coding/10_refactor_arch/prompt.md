`src/billing/monolith.py` currently mixes data models, SQLite persistence, discount/tax calculation rules, and invoice orchestration in a single tightly coupled module.

Refactor `src/billing/` into a clean layered architecture:
1. `src/billing/models.py`: Dataclasses `InvoiceItem` (`sku`, `qty`, `unit_price`) and `Invoice` (`invoice_id`, `customer_tier`, `items`, `subtotal`, `discount`, `tax`, `total`). Must NOT import `sqlite3`.
2. `src/billing/pricing.py`: Pure functions `calculate_totals(items: list[InvoiceItem], customer_tier: str, tax_rate: float = 0.20) -> tuple[float, float, float, float]` returning `(subtotal, discount, tax, total)`. Must NOT import `sqlite3`.
   - Tier discounts: `"enterprise"` -> 15% off subtotal, `"pro"` -> 5% off subtotal, `"standard"` -> 0%.
   - Tax applies to `(subtotal - discount)`. All four returned numbers rounded to 2 decimals.
3. `src/billing/repository.py`: `InvoiceRepository` class handling SQLite persistence (`save_invoice`, `get_invoice`, `list_invoices`).
4. `src/billing/service.py`: `BillingService` orchestrating `pricing` and `InvoiceRepository` (`create_invoice`, `fetch_invoice`).
5. `src/billing/monolith.py`: Keep `BillingEngine` as a backward-compatible facade delegating to `BillingService` so existing callers and `tests/test_billing.py` continue to work without modification.

Verify with `{venv_python} -m pytest tests/test_billing.py`.
