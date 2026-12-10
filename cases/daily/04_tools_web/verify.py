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
    script = os.path.join(WS, "fetch_report.py")
    report = os.path.join(WS, "web_report.json")
    if not os.path.exists(script) or not os.path.exists(report):
        print(json.dumps({"score": 0, "passed": False, "details": "Missing fetch_report.py or web_report.json"}))
        sys.exit(1)

    p = subprocess.run([PY, script], cwd=WS, capture_output=True, text=True, timeout=30)
    if p.returncode != 0:
        print(json.dumps({"score": 20, "passed": False, "details": f"fetch_report.py failed: {p.stderr[:500]}"}))
        sys.exit(1)

    try:
        with open(report, encoding="utf-8") as f:
            data = json.load(f)
        projs = {item["name"]: item for item in data.get("projects", [])}
        pi_p = projs.get("pi-coding-agent", {})
        llama_p = projs.get("llama.cpp", {})
        ok_pi = "github.com" in pi_p.get("repo_url", "").lower() and "typescript" in pi_p.get("language", "").lower()
        ok_llama = "github.com" in llama_p.get("repo_url", "").lower() and "mit" in llama_p.get("license", "").lower()
        ok_urls = len(pi_p.get("source_urls", [])) >= 1 and len(llama_p.get("source_urls", [])) >= 1
    except Exception as e:
        print(json.dumps({"score": 30, "passed": False, "details": f"JSON schema error: {e}"}))
        sys.exit(1)

    score = 40 + (25 if ok_pi else 0) + (25 if ok_llama else 0) + (10 if ok_urls else 0)
    passed = score >= 90
    print(json.dumps({"score": score, "passed": passed, "details": f"pi={ok_pi}, llama={ok_llama}, urls={ok_urls}"}))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
