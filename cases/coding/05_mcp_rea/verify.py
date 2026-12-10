#!/usr/bin/env python3
import json
import os
import subprocess
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))


def main():
    sol_path = os.path.join(WS, "re_solution.json")
    bin_path = os.path.join(WS, "vault_gate")
    if not os.path.exists(sol_path):
        print(json.dumps({"score": 0, "passed": False, "details": "Missing re_solution.json"}))
        sys.exit(1)

    try:
        with open(sol_path, encoding="utf-8") as f:
            sol = json.load(f)
        magic = sol.get("magic_hex", "").strip().lower()
        token = sol.get("valid_token", "").strip()
    except Exception as e:
        print(json.dumps({"score": 10, "passed": False, "details": f"Invalid JSON: {e}"}))
        sys.exit(1)

    p = subprocess.run([bin_path, token], capture_output=True, text=True, timeout=10)
    bin_ok = p.returncode == 0 and "ACCESS_GRANTED" in p.stdout
    magic_ok = magic in ("0xcafebabe", "0x13572468", "0xdbdc89fa", "0xdb9c89fa")

    score = (70 if bin_ok else 0) + (30 if magic_ok else 0)
    passed = bin_ok and score >= 90
    print(json.dumps({"score": score, "passed": passed, "details": f"bin_ok={bin_ok}, magic_ok={magic_ok}, token={token}"}))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
