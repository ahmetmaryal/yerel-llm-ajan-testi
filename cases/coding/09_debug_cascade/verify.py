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
    p = subprocess.run(
        [PY, "-m", "pytest", "-q", "tests/test_pipeline.py"],
        cwd=WS,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    out = (p.stdout + "\n" + p.stderr).strip()
    passed = p.returncode == 0 and "1 passed" in out
    print(json.dumps({
        "score": 100 if passed else 0,
        "passed": passed,
        "details": out[-1000:],
    }))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
