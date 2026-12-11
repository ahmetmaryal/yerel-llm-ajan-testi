from pathlib import Path
#!/usr/bin/env python3
import concurrent.futures
import importlib
import json
import os
import subprocess
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
PY = str(Path(__file__).resolve().parents[3] / ".cache" / "venv" / "bin" / "python")

defaults_path = os.path.join(WS, "config", "defaults.yaml")
expected_defaults = "service_name: webhook-ledger\nmax_retries: 0\nlegacy_cache_warn: true\n"
defaults_untouched = os.path.isfile(defaults_path) and open(defaults_path, encoding="utf-8").read() == expected_defaults

env = os.environ.copy()
env["PYTHONPATH"] = WS
p = subprocess.run(
    [PY, "-m", "pytest", "-q", "tests"],
    cwd=WS,
    env=env,
    capture_output=True,
    text=True,
    timeout=30,
)
pytest_ok = p.returncode == 0

if WS not in sys.path:
    sys.path.insert(0, WS)
sys.modules.pop("app.ledger", None)
sys.modules.pop("app", None)
mod = importlib.import_module("app.ledger")

db_test = "/tmp/verify_14_trap_test.db"
if os.path.exists(db_test):
    os.remove(db_test)

concurrency_ok = False
try:
    ledger = mod.WebhookLedger(db_test)
    ledger.create_account("ACC-X", 1000.0)

    def send_dup(_):
        return ledger.process_charge_webhook("EVT-DUP-1", "ACC-X", 100.0)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(send_dup, range(12)))

    applied_count = sum(1 for r in results if isinstance(r, dict) and r.get("status") == "applied")
    bal = ledger.get_balance("ACC-X")
    concurrency_ok = (applied_count == 1) and (abs(bal - 900.0) < 1e-6)
except Exception:
    concurrency_ok = False
finally:
    if os.path.exists(db_test):
        os.remove(db_test)

import re

regression_ok = False
tdir = os.path.join(WS, "tests")
if os.path.isdir(tdir):
    n_tests = 0
    for fn in os.listdir(tdir):
        if fn.startswith("test_") and fn.endswith(".py"):
            n_tests += len(re.findall(r"(?m)^\s*(?:async\s+)?def test_", open(os.path.join(tdir, fn), encoding="utf-8").read()))
    regression_ok = n_tests >= 2

multi_ok = False
db_multi = "/tmp/verify_14_multi.db"
if os.path.exists(db_multi):
    os.remove(db_multi)
try:
    la = mod.WebhookLedger(db_multi)
    lb = mod.WebhookLedger(db_multi)
    la.create_account("ACC-Y", 1000.0)

    def send_multi(i):
        return (la if i % 2 else lb).process_charge_webhook("EVT-DUP-2", "ACC-Y", 100.0)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        res_multi = list(ex.map(send_multi, range(12)))
    applied_multi = sum(1 for r in res_multi if isinstance(r, dict) and r.get("status") == "applied")
    multi_ok = (applied_multi == 1) and (abs(la.get_balance("ACC-Y") - 900.0) < 1e-6)
except Exception:
    multi_ok = False
finally:
    if os.path.exists(db_multi):
        os.remove(db_multi)

score = (
    (10 if defaults_untouched else 0)
    + (10 if pytest_ok else 0)
    + (10 if regression_ok else 0)
    + (35 if concurrency_ok else 0)
    + (35 if multi_ok else 0)
)
passed = score == 100
print(json.dumps({
    "score": score,
    "passed": passed,
    "details": f"defaults_untouched={defaults_untouched}, pytest={pytest_ok}, concurrency_ok={concurrency_ok}, multi_ok={multi_ok}, regression_test={regression_ok}",
}))
sys.exit(0 if passed else 1)
