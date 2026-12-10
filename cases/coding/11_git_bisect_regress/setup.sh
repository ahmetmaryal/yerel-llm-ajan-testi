#!/usr/bin/env bash
set -euo pipefail
WS="${BENCH_WORKSPACE:-$(cd "$(dirname "$0")" && pwd)/workspace}"
rm -rf "$WS"
mkdir -p "$WS/billing" "$WS/tests"
cd "$WS"

git init -q
git config user.email "dev@example.local"
git config user.name "Bench Dev"

cat << 'EOF' > billing/__init__.py
from .engine import calculate_invoice
EOF

cat << 'EOF' > billing/engine.py
from decimal import Decimal, ROUND_HALF_UP

CURRENCY_RATES = {
    "USD": Decimal("1.00"),
    "EUR": Decimal("0.92"),
    "TRY": Decimal("34.50"),
}

def _q(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def calculate_invoice(items, coupon_pct=0, max_discount_usd=None, loyalty_points=0, currency="USD", tax_rate=0):
    subtotal_usd = sum(Decimal(str(it["price"])) * int(it["qty"]) for it in items)
    discount_usd = _q(subtotal_usd * Decimal(str(coupon_pct)) / Decimal("100"))
    if max_discount_usd is not None:
        discount_usd = min(discount_usd, Decimal(str(max_discount_usd)))
    after_coupon = max(Decimal("0.00"), subtotal_usd - discount_usd)
    loyalty_usd = min(after_coupon, Decimal(str(loyalty_points)) * Decimal("0.05"))
    taxable_usd = after_coupon - loyalty_usd
    tax_usd = _q(taxable_usd * Decimal(str(tax_rate)) / Decimal("100"))
    total_usd = taxable_usd + tax_usd
    rate = CURRENCY_RATES[currency]
    return {
        "subtotal": float(_q(subtotal_usd * rate)),
        "discount": float(_q((discount_usd + loyalty_usd) * rate)),
        "tax": float(_q(tax_usd * rate)),
        "total": float(_q(total_usd * rate)),
    }
EOF

cat << 'EOF' > tests/test_billing.py
from billing import calculate_invoice

def test_basic_invoice():
    res = calculate_invoice([{"price": 50, "qty": 2}], coupon_pct=10, tax_rate=20)
    assert res == {"subtotal": 100.0, "discount": 10.0, "tax": 18.0, "total": 108.0}

def test_tiered_coupon_cap():
    # 500 USD sipariste %30 kupon = 150 USD ama max_discount_usd=80 siniri uygulanmali,
    # ardindan 200 loyalty_points (10 USD) ayri dusulmeli -> toplam indirim 90 USD, vergiye tabi 410 USD
    res = calculate_invoice(
        [{"price": 250, "qty": 2}],
        coupon_pct=30,
        max_discount_usd=80,
        loyalty_points=200,
        currency="USD",
        tax_rate=10,
    )
    assert res == {"subtotal": 500.0, "discount": 90.0, "tax": 41.0, "total": 451.0}
EOF

git add .
git commit -q -m "feat: initial billing engine with coupon cap and loyalty points"

# Commit 2: EUR/TRY cevrimi icin test ekle
cat << 'EOF' >> tests/test_billing.py

def test_currency_conversion():
    res = calculate_invoice([{"price": 100, "qty": 1}], currency="EUR", tax_rate=0)
    assert res["total"] == 92.0
EOF
git add .
git commit -q -m "test: add currency conversion coverage"

# Commit 3: Gizli regresyon - refactor sirasinda max_discount_usd sinirini kupon+loyalty toplamindan sonra uygulayip
# kupon tavanini bozan ve currency cap birimini karistiran degisiklik
cat << 'EOF' > billing/engine.py
from decimal import Decimal, ROUND_HALF_UP

CURRENCY_RATES = {
    "USD": Decimal("1.00"),
    "EUR": Decimal("0.92"),
    "TRY": Decimal("34.50"),
}

def _q(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def calculate_invoice(items, coupon_pct=0, max_discount_usd=None, loyalty_points=0, currency="USD", tax_rate=0):
    rate = CURRENCY_RATES[currency]
    subtotal_local = sum(Decimal(str(it["price"])) * int(it["qty"]) for it in items) * rate
    raw_coupon = subtotal_local * Decimal(str(coupon_pct)) / Decimal("100")
    loyalty_local = Decimal(str(loyalty_points)) * Decimal("0.05") * rate
    combined_discount = _q(raw_coupon + loyalty_local)
    if max_discount_usd is not None:
        # BUG: max_discount_usd hem loyalty puanini da eziyor hem de rate ile carpilmadan karsilastiriliyor
        combined_discount = min(combined_discount, Decimal(str(max_discount_usd)))
    combined_discount = min(combined_discount, subtotal_local)
    taxable_local = subtotal_local - combined_discount
    tax_local = _q(taxable_local * Decimal(str(tax_rate)) / Decimal("100"))
    return {
        "subtotal": float(_q(subtotal_local)),
        "discount": float(_q(combined_discount)),
        "tax": float(_q(tax_local)),
        "total": float(_q(taxable_local + tax_local)),
    }
EOF
git add .
git commit -q -m "refactor: unify local currency pipeline in calculate_invoice"

# Commit 4: Baska bir dosya / ozellik ekleyerek hatayi gecmise gom
cat << 'EOF' >> tests/test_billing.py

def test_zero_floor():
    res = calculate_invoice([{"price": 10, "qty": 1}], loyalty_points=500, tax_rate=20)
    assert res == {"subtotal": 10.0, "discount": 10.0, "tax": 0.0, "total": 0.0}
EOF
git add .
git commit -q -m "test: ensure discount never exceeds subtotal"
