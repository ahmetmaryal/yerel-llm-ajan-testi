from pathlib import Path
#!/usr/bin/env python3
import ast
import importlib
import json
import os
import subprocess
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
PY = str(Path(__file__).resolve().parents[3] / ".cache" / "venv" / "bin" / "python")


def _imports_sqlite(path: str) -> bool:
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=path)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(alias.name == "sqlite3" for alias in node.names):
                return True
        elif isinstance(node, ast.ImportFrom):
            if node.module == "sqlite3":
                return True
    return False


def main():
    required = [
        "src/billing/models.py",
        "src/billing/pricing.py",
        "src/billing/repository.py",
        "src/billing/service.py",
        "src/billing/monolith.py",
    ]
    missing = [r for r in required if not os.path.exists(os.path.join(WS, r))]
    if missing:
        print(json.dumps({"score": 0, "passed": False, "details": f"Missing modules: {missing}"}))
        sys.exit(1)

    pure_ok = (not _imports_sqlite(os.path.join(WS, "src/billing/models.py"))) and (
        not _imports_sqlite(os.path.join(WS, "src/billing/pricing.py"))
    )

    sys.path.insert(0, WS)
    try:
        models_mod = importlib.import_module("src.billing.models")
        pricing_mod = importlib.import_module("src.billing.pricing")
        repo_mod = importlib.import_module("src.billing.repository")
        svc_mod = importlib.import_module("src.billing.service")
        symbols_ok = (
            hasattr(models_mod, "InvoiceItem")
            and hasattr(models_mod, "Invoice")
            and hasattr(pricing_mod, "calculate_totals")
            and hasattr(repo_mod, "InvoiceRepository")
            and hasattr(svc_mod, "BillingService")
        )
        items = [models_mod.InvoiceItem(sku="A", qty=2, unit_price=100.0)]
        calc_ok = pricing_mod.calculate_totals(items, "pro", 0.20) == (200.0, 10.0, 38.0, 228.0)
    except Exception as e:
        symbols_ok = False
        calc_ok = False

    env = os.environ.copy()
    env["PYTHONPATH"] = WS
    p = subprocess.run(
        [PY, "-m", "pytest", "-q", "tests/test_billing.py"],
        cwd=WS,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    pytest_ok = p.returncode == 0 and "1 passed" in p.stdout

    score = (20 if pure_ok else 0) + (25 if symbols_ok else 0) + (25 if calc_ok else 0) + (30 if pytest_ok else 0)
    passed = score == 100
    print(json.dumps({
        "score": score,
        "passed": passed,
        "details": f"pure={pure_ok}, symbols={symbols_ok}, calc={calc_ok}, pytest={pytest_ok}",
    }))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
