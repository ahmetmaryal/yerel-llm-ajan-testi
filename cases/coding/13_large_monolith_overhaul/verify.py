#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
PY = str(Path(__file__).resolve().parents[3] / ".cache" / "venv" / "bin" / "python")
HIDDEN = os.path.join(CASE_DIR, "hidden", "test_contract.py")
HIDDEN_TOTAL = 6

DOMAINS = ["orders", "payments", "shipping", "notifications", "reporting"]
pkg_files = ["platform_pkg/__init__.py", "platform_pkg/models.py", "platform_pkg/orchestrator.py"] + ["platform_pkg/%s.py" % d for d in DOMAINS]
mono_files = ["legacy_monolith/%s_mono.py" % d for d in DOMAINS]
modules = ["platform_pkg.models", "platform_pkg.orchestrator"] + ["platform_pkg." + d for d in DOMAINS] + ["legacy_monolith." + d + "_mono" for d in DOMAINS]

pkg_ok = all(os.path.isfile(os.path.join(WS, f)) for f in pkg_files)
mono_ok = all(os.path.isfile(os.path.join(WS, f)) for f in mono_files)
split_non_empty = pkg_ok and all(os.path.getsize(os.path.join(WS, f)) > 200 for f in pkg_files if not f.endswith("__init__.py"))
files_ok = pkg_ok and mono_ok and split_non_empty

env = os.environ.copy()
env["PYTHONPATH"] = WS

imports_ok = False
if files_ok:
    code = "import importlib\nfor m in " + repr(modules) + ":\n    importlib.import_module(m)\n"
    p_imp = subprocess.run([PY, "-c", code], cwd=WS, env=env, capture_output=True, text=True, timeout=60)
    imports_ok = p_imp.returncode == 0

p = subprocess.run([PY, "-m", "pytest", "-q", "tests"], cwd=WS, env=env, capture_output=True, text=True, timeout=120)
pytest_ok = files_ok and p.returncode == 0

hidden_pass = 0
if os.path.exists(HIDDEN):
    tmp = tempfile.mkdtemp(prefix="hidden13_")
    try:
        shutil.copy(HIDDEN, tmp)
        xml_path = os.path.join(tmp, "r.xml")
        subprocess.run([PY, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider", "--junitxml", xml_path, os.path.join(tmp, "test_contract.py")], cwd=WS, env=env, capture_output=True, text=True, timeout=120)
        root = ET.parse(xml_path).getroot()
        suite = root if root.tag == "testsuite" else root.find("testsuite")
        bad = int(suite.get("failures", 0)) + int(suite.get("errors", 0)) + int(suite.get("skipped", 0))
        hidden_pass = max(0, int(suite.get("tests", 0)) - bad)
    except Exception:
        hidden_pass = 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
hidden_pass = min(hidden_pass, HIDDEN_TOTAL)

test_dir = os.path.join(WS, "tests")
test_files = [f for f in os.listdir(test_dir) if f.startswith("test_") and f.endswith(".py")] if os.path.isdir(test_dir) else []
added_tests_ok = len(test_files) >= 2

score = (10 if files_ok else 0) + (10 if imports_ok else 0) + (10 if pytest_ok else 0) + round(55 * hidden_pass / HIDDEN_TOTAL) + (15 if added_tests_ok else 0)
print(json.dumps({"score": score, "passed": score == 100, "details": "files=%s, imports=%s, pytest=%s, hidden=%d/%d, tests=%d" % (files_ok, imports_ok, pytest_ok, hidden_pass, HIDDEN_TOTAL, len(test_files))}))
sys.exit(0 if score == 100 else 1)
