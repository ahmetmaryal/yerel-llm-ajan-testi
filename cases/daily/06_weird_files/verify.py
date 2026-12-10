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
    script = os.path.join(WS, "parse_weird.py")
    out_json = os.path.join(WS, "normalized_inventory.json")
    if not os.path.exists(script) or not os.path.exists(out_json):
        print(json.dumps({"score": 0, "passed": False, "details": "Missing parse_weird.py or normalized_inventory.json"}))
        sys.exit(1)

    p = subprocess.run([PY, script], cwd=WS, capture_output=True, text=True, timeout=20)
    if p.returncode != 0:
        print(json.dumps({"score": 10, "passed": False, "details": f"parse_weird.py failed: {p.stderr[:400]}"}))
        sys.exit(1)

    try:
        with open(out_json, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(json.dumps({"score": 15, "passed": False, "details": f"Invalid JSON: {e}"}))
        sys.exit(1)

    expected_users = [
        {"id": 101, "name": "Şebnem Öztürk", "city": "İzmir"},
        {"id": 102, "name": "Çağrı Yılmaz", "city": "İstanbul"},
        {"id": 104, "name": "Işıl Aydın", "city": "Eskişehir"},
    ]
    ok_csv = data.get("active_users") == expected_users
    ok_gz = data.get("valid_ok_bytes") == 5000
    ok_db = abs(float(data.get("avg_enabled_latency_ms", -1)) - 15.33) < 0.02
    ok_bin = data.get("binary_header") == {
        "magic": "WIRD",
        "version": 2,
        "checksums": [0x10203040, 0xAABBCCDD, 0x00FF00FF],
    }

    score = (25 if ok_csv else 0) + (25 if ok_gz else 0) + (25 if ok_db else 0) + (25 if ok_bin else 0)
    passed = score == 100
    print(json.dumps({
        "score": score,
        "passed": passed,
        "details": f"csv={ok_csv}, gz={ok_gz}, db={ok_db}, bin={ok_bin}",
    }))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
