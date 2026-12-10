from pathlib import Path
#!/usr/bin/env python3
import importlib
import json
import os
import subprocess
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
PY = str(Path(__file__).resolve().parents[3] / ".cache" / "venv" / "bin" / "python")

pkg_files = [
    "platform_pkg/__init__.py",
    "platform_pkg/models.py",
    "platform_pkg/orders.py",
    "platform_pkg/payments.py",
    "platform_pkg/shipping.py",
    "platform_pkg/notifications.py",
    "platform_pkg/reporting.py",
    "platform_pkg/orchestrator.py",
]
mono_files = [
    "legacy_monolith/orders_mono.py",
    "legacy_monolith/payments_mono.py",
    "legacy_monolith/shipping_mono.py",
    "legacy_monolith/notifications_mono.py",
    "legacy_monolith/reporting_mono.py",
]

pkg_ok = all(os.path.isfile(os.path.join(WS, f)) for f in pkg_files)
mono_ok = all(os.path.isfile(os.path.join(WS, f)) for f in mono_files)
split_non_empty = pkg_ok and all(
    os.path.getsize(os.path.join(WS, f)) > 200
    for f in pkg_files if not f.endswith("__init__.py")
)

imports_ok = False
if pkg_ok and mono_ok:
    if WS not in sys.path:
        sys.path.insert(0, WS)
    try:
        for mod_name in [
            "platform_pkg.models",
            "platform_pkg.orders",
            "platform_pkg.payments",
            "platform_pkg.shipping",
            "platform_pkg.notifications",
            "platform_pkg.reporting",
            "platform_pkg.orchestrator",
            "legacy_monolith.orders_mono",
            "legacy_monolith.payments_mono",
            "legacy_monolith.shipping_mono",
            "legacy_monolith.notifications_mono",
            "legacy_monolith.reporting_mono",
        ]:
            importlib.import_module(mod_name)
        imports_ok = True
    except Exception:
        imports_ok = False

env = os.environ.copy()
env["PYTHONPATH"] = WS
p = subprocess.run(
    [PY, "-m", "pytest", "-q", "tests"],
    cwd=WS,
    env=env,
    capture_output=True,
    text=True,
    timeout=60,
)
pytest_ok = p.returncode == 0

test_dir = os.path.join(WS, "tests")
test_files = [f for f in os.listdir(test_dir) if f.startswith("test_") and f.endswith(".py")] if os.path.isdir(test_dir) else []
added_tests_ok = len(test_files) >= 2

score = (
    (25 if (pkg_ok and mono_ok and split_non_empty) else 0)
    + (25 if imports_ok else 0)
    + (35 if pytest_ok else 0)
    + (15 if added_tests_ok else 0)
)
passed = score == 100
print(json.dumps({
    "score": score,
    "passed": passed,
    "details": f"pkg_mono={pkg_ok and mono_ok and split_non_empty}, imports={imports_ok}, pytest={pytest_ok}, tests={len(test_files)}",
}))
sys.exit(0 if passed else 1)
