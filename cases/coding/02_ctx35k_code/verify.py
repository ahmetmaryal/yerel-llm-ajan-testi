from pathlib import Path
#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
EXP = os.path.join(CASE_DIR, "expected")
PY = str(Path(__file__).resolve().parents[3] / ".cache" / "venv" / "bin" / "python")

TEST_REL = "tests/test_screen_padding_fix.py"

def main():
    src = os.path.join(EXP, TEST_REL)
    dst = os.path.join(WS, TEST_REL)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)

    env = os.environ.copy()
    env["PYTHONPATH"] = os.path.join(WS, "src")

    proc = subprocess.run(
        [PY, "-m", "pytest", "-q", TEST_REL],
        cwd=WS,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )

    out = (proc.stdout + "\n" + proc.stderr).strip()
    passed = proc.returncode == 0 and " passed" in out and " failed" not in out and " error" not in out.lower()
    print(json.dumps({
        "score": 100 if passed else 0,
        "passed": passed,
        "details": out[-1500:],
    }))
    sys.exit(0 if passed else 1)

if __name__ == "__main__":
    main()
