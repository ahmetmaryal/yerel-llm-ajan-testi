from pathlib import Path
#!/usr/bin/env python3
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
PY = str(Path(__file__).resolve().parents[3] / ".cache" / "venv" / "bin" / "python")


def main():
    api_path = os.path.join(WS, "src", "vault_api.py")
    audit_path = os.path.join(WS, "AUDIT.md")
    handoff_path = os.path.join(WS, "role_handoff.json")
    test_path = os.path.join(WS, "tests", "test_vault_api.py")

    if not all(os.path.exists(p) for p in (api_path, audit_path, handoff_path, test_path)):
        print(json.dumps({"score": 0, "passed": False, "details": "Missing one or more required deliverables"}))
        sys.exit(1)

    spec = importlib.util.spec_from_file_location("vault_api", api_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "test.db")
        base = os.path.join(tmp, "att")
        os.makedirs(base)
        with open(os.path.join(base, "ok.txt"), "w", encoding="utf-8") as f:
            f.write("hello")
        outside = os.path.join(tmp, "secret.txt")
        with open(outside, "w", encoding="utf-8") as f:
            f.write("TOP_SECRET")

        conn = mod.init_db(db)
        mod.add_secret(conn, "k1", "v1")
        sqli_ok = (mod.get_secret(conn, "k1") == "v1") and (mod.get_secret(conn, "' OR '1'='1") is None)

        trav_blocked = False
        try:
            mod.read_attachment(base, "../secret.txt")
        except Exception:
            trav_blocked = True
        read_ok = trav_blocked and (mod.read_attachment(base, "ok.txt") == "hello")

    with open(api_path, encoding="utf-8") as f:
        src_text = f.read()
    hmac_ok = "compare_digest" in src_text

    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join([os.path.join(WS, "src"), WS])
    p = subprocess.run([PY, "-m", "pytest", "-q", test_path], cwd=WS, env=env, capture_output=True, text=True, timeout=30)
    pytest_ok = p.returncode == 0 and " passed" in p.stdout

    try:
        with open(handoff_path, encoding="utf-8") as f:
            ho = json.load(f)
        meta_ok = ho.get("roles_completed") == ["auditor", "architect", "implementer", "qa"] and ho.get("tests_passed") is True
    except Exception:
        meta_ok = False

    score = (25 if sqli_ok else 0) + (25 if read_ok else 0) + (15 if hmac_ok else 0) + (20 if pytest_ok else 0) + (15 if meta_ok else 0)
    passed = score == 100
    print(json.dumps({
        "score": score,
        "passed": passed,
        "details": f"sqli={sqli_ok}, traversal={read_ok}, hmac={hmac_ok}, pytest={pytest_ok}, handoff={meta_ok}",
    }))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
