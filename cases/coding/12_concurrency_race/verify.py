from pathlib import Path
#!/usr/bin/env python3
import json
import os
import subprocess
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
PY = str(Path(__file__).resolve().parents[3] / ".cache" / "venv" / "bin" / "python")

STRESS_CODE = """import asyncio
from scheduler import AsyncBatchDispatcher

async def main():
    cnt = 0
    async def w(k, p):
        nonlocal cnt
        cnt += 1
        await asyncio.sleep(0.03)
        return f"{k}-{p}"

    d = AsyncBatchDispatcher(w)
    tasks = [asyncio.create_task(d.submit("same", i)) for i in range(40)]
    await asyncio.sleep(0.005)
    for t in tasks[:15]:
        t.cancel()
    res = await asyncio.gather(*tasks[15:])
    assert all(r == "same-0" for r in res) and cnt == 1, f"cnt={cnt}"
    await d.shutdown()
    assert len(asyncio.all_tasks()) == 1

asyncio.run(main())
"""

def main():
    env = os.environ.copy()
    env["PYTHONPATH"] = WS
    p1 = subprocess.run([PY, "-m", "pytest", "-q"], cwd=WS, env=env, capture_output=True, text=True, timeout=30)
    p2 = subprocess.run([PY, "-c", STRESS_CODE], cwd=WS, env=env, capture_output=True, text=True, timeout=30)
    passed = (p1.returncode == 0) and (p2.returncode == 0)
    out = (p1.stdout + "\n" + p1.stderr + "\n" + p2.stderr).strip()
    print(json.dumps({"score": 100 if passed else 0, "passed": passed, "details": out[-1000:]}))
    sys.exit(0 if passed else 1)

if __name__ == "__main__":
    main()
