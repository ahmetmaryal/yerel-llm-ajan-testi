from pathlib import Path
#!/usr/bin/env python3
import json
import os
import subprocess
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
PY = str(Path(__file__).resolve().parents[3] / ".cache" / "venv" / "bin" / "python")

def main():
    env = os.environ.copy()
    env["PYTHONPATH"] = WS
    # Ekstra gizli cap + multi-currency kontrolu
    check_code = (
        "from billing import calculate_invoice; "
        "r1 = calculate_invoice([{'price': 250, 'qty': 2}], coupon_pct=30, max_discount_usd=80, loyalty_points=200, currency='USD', tax_rate=10); "
        "assert r1 == {'subtotal': 500.0, 'discount': 90.0, 'tax': 41.0, 'total': 451.0}, f'r1={r1}'; "
        "r2 = calculate_invoice([{'price': 250, 'qty': 2}], coupon_pct=30, max_discount_usd=80, loyalty_points=200, currency='EUR', tax_rate=10); "
        "assert r2 == {'subtotal': 460.0, 'discount': 82.8, 'tax': 37.72, 'total': 414.92}, f'r2={r2}'; "
    )
    p1 = subprocess.run([PY, "-m", "pytest", "-q"], cwd=WS, env=env, capture_output=True, text=True, timeout=30)
    p2 = subprocess.run([PY, "-c", check_code], cwd=WS, env=env, capture_output=True, text=True, timeout=30)
    passed = (p1.returncode == 0) and (p2.returncode == 0)
    out = (p1.stdout + "\n" + p1.stderr + "\n" + p2.stderr).strip()
    print(json.dumps({"score": 100 if passed else 0, "passed": passed, "details": out[-1000:]}))
    sys.exit(0 if passed else 1)

if __name__ == "__main__":
    main()
