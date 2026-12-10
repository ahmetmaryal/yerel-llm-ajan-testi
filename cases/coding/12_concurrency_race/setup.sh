#!/usr/bin/env bash
set -euo pipefail
WS="${BENCH_WORKSPACE:-$(cd "$(dirname "$0")" && pwd)/workspace}"
rm -rf "$WS"
mkdir -p "$WS/scheduler" "$WS/tests"

cat << 'EOF' > "$WS/scheduler/__init__.py"
from .pool import AsyncBatchDispatcher
EOF

cat << 'EOF' > "$WS/scheduler/pool.py"
import asyncio

class AsyncBatchDispatcher:
    def __init__(self, worker_fn):
        self.worker_fn = worker_fn
        self._inflight = {}
        self._closed = False

    async def submit(self, key, payload):
        if key in self._inflight:
            return await self._inflight[key]
        task = asyncio.create_task(self.worker_fn(key, payload))
        self._inflight[key] = task
        try:
            res = await task
            return res
        finally:
            self._inflight.pop(key, None)

    async def shutdown(self):
        self._closed = True
EOF

cat << 'EOF' > "$WS/tests/test_pool.py"
import asyncio
import pytest
from scheduler import AsyncBatchDispatcher

def test_dedup_and_cancel_isolation():
    async def run():
        calls = 0
        async def slow_worker(key, payload):
            nonlocal calls
            calls += 1
            await asyncio.sleep(0.08)
            return f"{key}:{payload}"

        disp = AsyncBatchDispatcher(slow_worker)
        t1 = asyncio.create_task(disp.submit("k1", "v1"))
        await asyncio.sleep(0.01)
        t2 = asyncio.create_task(disp.submit("k1", "v1"))
        await asyncio.sleep(0.01)
        t1.cancel()
        with pytest.raises(asyncio.CancelledError):
            await t1
        # t1 iptal edilse bile t2 kendi sonucunu almali ve worker sadece 1 kez calismali
        assert await asyncio.wait_for(t2, timeout=1.0) == "k1:v1"
        assert calls == 1

        await disp.shutdown()
        with pytest.raises(RuntimeError):
            await disp.submit("k2", "v2")

    asyncio.run(run())
EOF
