from pathlib import Path
#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
EXP_TESTS = os.path.join(CASE_DIR, "expected", "tests", "durable_exec")
WS_TESTS = os.path.join(WS, "tests", "durable_exec")
PY = str(Path(__file__).resolve().parents[3] / ".cache" / "venv" / "bin" / "python")
ENV = dict(os.environ, PYTHONPATH=os.pathsep.join([os.path.join(WS, "pydantic_ai_slim"), os.path.join(WS, "pydantic_graph"), WS]))

DIRECT_CHECK = """
import asyncio, sys
sys.path.insert(0, "pydantic_ai_slim")
from pydantic_ai._enqueue import EnqueueGuard, recording_unit_side_effects
from pydantic_ai.durable_exec._codec import JSON_CODEC
from pydantic_ai.durable_exec._toolset import (
    CallToolResult,
    record_tool_call_result,
    tool_call_side_effects,
    unwrap_tool_call_result,
)
from pydantic_ai.messages import ToolReturn
from pydantic_ai.models.test import TestModel
from pydantic_ai.tools import RunContext
from pydantic_ai.usage import RunUsage

async def check():
    returned = ToolReturn("synced", content=[{"not": "user content"}])
    with recording_unit_side_effects():
        ctx = RunContext(
            deps=None,
            model=TestModel(),
            usage=RunUsage(),
            tool_call_id="call-1",
            tool_name="sync_files",
            pending_messages=EnqueueGuard("activity", "workflow"),
            _event_stream_buffer=[],
        )
        async def sync_files():
            ctx.enqueue("Sync finished.")
            return returned
        recorded = await record_tool_call_result(sync_files())

    effects = tool_call_side_effects(recorded)
    assert effects is not None, "side_effects missing on recorded raw-content ToolReturn"
    payload = JSON_CODEC.dump(CallToolResult, recorded)
    decoded = JSON_CODEC.load(CallToolResult, payload)
    assert decoded.side_effects is not None
    assert unwrap_tool_call_result(decoded) == returned
    assert decoded.side_effects.enqueued[0].enqueue_id == effects.enqueued[0].enqueue_id

asyncio.run(check())
print("DIRECT_RAW_CONTENT_SIDE_EFFECTS_OK")
"""


def main():
    p_direct = subprocess.run([PY, "-c", DIRECT_CHECK], cwd=WS, env=ENV, capture_output=True, text=True, timeout=60)
    if p_direct.returncode != 0 or "DIRECT_RAW_CONTENT_SIDE_EFFECTS_OK" not in p_direct.stdout:
        err = (p_direct.stdout + "\n" + p_direct.stderr).strip()
        print(json.dumps({
            "score": 0,
            "passed": False,
            "details": f"Direct regression check failed: {err[-1000:]}",
        }))
        sys.exit(1)

    backups = {}
    for fname in ("test_durable_unit_side_effects.py", "test_dbos.py", "test_durable_exec_compat.py"):
        dst = os.path.join(WS_TESTS, fname)
        src = os.path.join(EXP_TESTS, fname)
        if os.path.exists(dst):
            with open(dst, "rb") as f:
                backups[dst] = f.read()
        shutil.copyfile(src, dst)

    try:
        cmd = [
            PY,
            "-m",
            "pytest",
            "-q",
            "-o",
            "asyncio_default_fixture_loop_scope=function",
            "-W",
            "ignore::pytest.PytestDeprecationWarning",
            "-k",
            "not test_mcp",
            "tests/durable_exec/test_durable_unit_side_effects.py",
            "tests/durable_exec/test_dbos.py",
            "tests/durable_exec/test_durable_exec_compat.py",
        ]
        p = subprocess.run(cmd, cwd=WS, env=ENV, capture_output=True, text=True, timeout=180)
        out = (p.stdout + "\n" + p.stderr).strip()
        passed = p.returncode == 0
        print(json.dumps({
            "score": 100 if passed else 0,
            "passed": passed,
            "details": out[-1200:],
        }))
        sys.exit(0 if passed else 1)
    finally:
        for dst, raw in backups.items():
            with open(dst, "wb") as f:
                f.write(raw)


if __name__ == "__main__":
    main()
