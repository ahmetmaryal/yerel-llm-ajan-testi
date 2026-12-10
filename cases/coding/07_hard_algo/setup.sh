#!/usr/bin/env bash
set -euo pipefail
CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
rm -rf "$CASE_DIR/workspace"
mkdir -p "$CASE_DIR/workspace"
