#!/usr/bin/env bash
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
set -euo pipefail

CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$REPO_ROOT/.cache/repos/pydantic-ai"
COMMIT="67b18fb424d2b223c10df7a931b71d237a5dd780"
WS="$CASE_DIR/workspace"
EXP="$CASE_DIR/expected" TMP_TAR="/tmp/bench_case01_$$.tar"

rm -rf "$WS" "$EXP" "$TMP_TAR"
mkdir -p "$WS" "$EXP"

git --git-dir="$REPO/.git" archive --format=tar -o "$TMP_TAR" "${COMMIT}^"
tar -xf "$TMP_TAR" -C "$WS"
rm -f "$TMP_TAR"

for f in \
  pydantic_ai_slim/pydantic_ai/durable_exec/_toolset.py \
  tests/durable_exec/test_dbos.py \
  tests/durable_exec/test_durable_exec_compat.py \
  tests/durable_exec/test_durable_unit_side_effects.py
do
  mkdir -p "$EXP/$(dirname "$f")"
  git --git-dir="$REPO/.git" show "${COMMIT}:${f}" > "$EXP/${f}"
done
