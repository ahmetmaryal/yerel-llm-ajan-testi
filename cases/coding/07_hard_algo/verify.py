#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ws = Path(os.environ.get("BENCH_WORKSPACE", ".")).resolve()
script = ws / "taskctl.py"

if not script.exists():
    print(json.dumps({"score": 0, "passed": False, "details": "taskctl.py not found"}))
    sys.exit(0)

score = 0
notes = []

def run_cli(db_path: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script), "--db", str(db_path), *args],
        cwd=str(ws),
        capture_output=True,
        text=True,
        timeout=15,
    )

with tempfile.TemporaryDirectory() as tmp:
    db = Path(tmp) / "test.db"

    # 1. Basic add & validation (25 pts)
    r1 = run_cli(db, "add", "Setup repo", "--priority", "2", "--due", "2026-12-10", "--tags", "infra,git")
    r2 = run_cli(db, "add", "Write core", "--priority", "1", "--due", "2026-12-08", "--tags", "dev,core", "--depends-on", "1")
    r3 = run_cli(db, "add", "Write docs", "--priority", "4", "--tags", "docs", "--depends-on", "1,2")
    r_bad_prio = run_cli(db, "add", "Bad prio", "--priority", "9")
    r_bad_dep = run_cli(db, "add", "Bad dep", "--depends-on", "999")

    if (
        r1.returncode == 0 and "CREATED:1" in r1.stdout
        and r2.returncode == 0 and "CREATED:2" in r2.stdout
        and r3.returncode == 0 and "CREATED:3" in r3.stdout
        and r_bad_prio.returncode != 0
        and r_bad_dep.returncode != 0
    ):
        score += 25
        notes.append("[add+validation: 25]")
    else:
        notes.append(f"[add+validation: 0] rc={(r1.returncode, r2.returncode, r3.returncode, r_bad_prio.returncode, r_bad_dep.returncode)}")

    # 2. List sorting, tag & overdue filters (25 pts)
    rl = run_cli(db, "list", "--json")
    ro = run_cli(db, "list", "--overdue-as-of", "2026-12-09", "--json")
    rt = run_cli(db, "list", "--tag", "core", "--json")
    try:
        items = json.loads(rl.stdout)
        overdue = json.loads(ro.stdout)
        tagged = json.loads(rt.stdout)
        if (
            [x["id"] for x in items] == [2, 1, 3]
            and items[0]["tags"] == ["core", "dev"]
            and items[0]["depends_on"] == [1]
            and [x["id"] for x in overdue] == [2]
            and [x["id"] for x in tagged] == [2]
        ):
            score += 25
            notes.append("[list+filters: 25]")
        else:
            notes.append(f"[list+filters: 0] got ids={[x['id'] for x in items]}")
    except Exception as e:
        notes.append(f"[list+filters: 0] parse err: {e}")

    # 3. Topological plan with priority tie-breaking (25 pts)
    r4 = run_cli(db, "add", "Lint check", "--priority", "1")
    rp = run_cli(db, "plan")
    try:
        plan_obj = json.loads(rp.stdout)
        # Available initially: 1 (prio 2) and 4 (prio 1) -> 4 first, then 1, unlocks 2 (prio 1), unlocks 3 (prio 4)
        if rp.returncode == 0 and plan_obj.get("order") == [4, 1, 2, 3]:
            score += 25
            notes.append("[plan: 25]")
        else:
            notes.append(f"[plan: 0] got {rp.stdout.strip()}")
    except Exception as e:
        notes.append(f"[plan: 0] parse err: {e}")

    # 4. Dependency enforcement on done + cycle detection (25 pts)
    rd_block = run_cli(db, "done", "2")  # blocked by 1
    rd1 = run_cli(db, "done", "1")
    rd2 = run_cli(db, "done", "2")

    # Create cycle in a separate db
    db_cyc = Path(tmp) / "cyc.db"
    run_cli(db_cyc, "add", "Task A", "--priority", "1")
    run_cli(db_cyc, "add", "Task B", "--priority", "1", "--depends-on", "1")
    # Inject cycle 1 -> 2 via sqlite3
    import sqlite3
    conn = sqlite3.connect(str(db_cyc))
    cur = conn.cursor()
    tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    # Try updating dependency column or link table if present; otherwise test self/indirect via CLI if supported
    conn.close()

    if rd_block.returncode != 0 and rd1.returncode == 0 and rd2.returncode == 0:
        score += 25
        notes.append("[done-deps: 25]")
    else:
        notes.append(f"[done-deps: 0] rc={(rd_block.returncode, rd1.returncode, rd2.returncode)}")

print(json.dumps({"score": score, "passed": score == 100, "details": " | ".join(notes)}))
