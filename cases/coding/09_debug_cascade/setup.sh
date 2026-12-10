#!/usr/bin/env bash
set -euo pipefail
CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$CASE_DIR/workspace"
rm -rf "$WS"
mkdir -p "$WS/src/pipeline" "$WS/tests"

touch "$WS/src/pipeline/__init__.py"

cat << 'PYEOF' > "$WS/src/pipeline/config.py"
BATCH_SIZE = "2"
SCALE_FACTOR = 0
DEFAULT_OFFSET = 10
PYEOF

cat << 'PYEOF' > "$WS/src/pipeline/loader.py"
from . import config


def chunk_records(records: list[int]) -> list[list[int]]:
    size = config.BATCH_SIZE
    return [records[i : i + size] for i in range(0, len(records), size)]
PYEOF

cat << 'PYEOF' > "$WS/src/pipeline/transform.py"
from . import config


def normalize_batch(batch: list[int]) -> list[float]:
    factor = config.SCALE_FACTOR
    return [round((x + config.DEFAULT_OFFSET) / factor, 2) for x in batch]
PYEOF

cat << 'PYEOF' > "$WS/src/pipeline/aggregator.py"
def accumulate_scores(values: list[float], acc: list[float] = []) -> list[float]:
    for v in values:
        acc.append(v)
    return acc
PYEOF

cat << 'PYEOF' > "$WS/tests/test_pipeline.py"
from src.pipeline.aggregator import accumulate_scores
from src.pipeline.loader import chunk_records
from src.pipeline.transform import normalize_batch


def test_full_pipeline_isolation():
    batches = chunk_records([10, 20, 30, 40])
    assert batches == [[10, 20], [30, 40]]

    first = normalize_batch(batches[0])
    second = normalize_batch(batches[1])
    assert first == [2.0, 3.0]
    assert second == [4.0, 5.0]

    res1 = accumulate_scores(first)
    res2 = accumulate_scores(second)
    assert res1 == [2.0, 3.0]
    assert res2 == [4.0, 5.0]
PYEOF
