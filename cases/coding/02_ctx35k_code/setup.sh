#!/usr/bin/env bash
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
set -euo pipefail

CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$REPO_ROOT/.cache/repos/textual"
COMMIT="e02c6cc01461d93141e9ef5dac5a6f029c6ef616"
WS="$CASE_DIR/workspace"
EXP="$CASE_DIR/expected" TMP_TAR="/tmp/bench_case02_textual_$$.tar"

rm -rf "$WS" "$EXP" "$TMP_TAR"
mkdir -p "$WS" "$EXP"

git --git-dir="$REPO/.git" archive --format=tar -o "$TMP_TAR" "${COMMIT}^"
tar -xf "$TMP_TAR" -C "$WS"
rm -f "$TMP_TAR"

for f in \
  src/textual/_compositor.py \
  src/textual/pilot.py \
  src/textual/screen.py
do
  mkdir -p "$EXP/$(dirname "$f")"
  git --git-dir="$REPO/.git" show "${COMMIT}:${f}" > "$EXP/${f}"
done

mkdir -p "$EXP/tests"
cat << 'PYTEST_EOF' > "$EXP/tests/test_screen_padding_fix.py"
from textual.app import App, ComposeResult
from textual.widgets import Static


class LeftPaddingSelectApp(App):
    CSS = "Screen { padding: 1 1 }"

    def compose(self) -> ComposeResult:
        yield Static(
            "Click or drag-select starting at the very left edge (column 0)."
        )


class TopPaddingDragApp(App):
    CSS = "Screen { padding: 1 1 }"

    def compose(self) -> ComposeResult:
        yield Static("Call me Ishael")


async def test_screen_padding_select() -> None:
    app = LeftPaddingSelectApp()
    async with app.run_test() as pilot:
        await pilot.mouse_down(offset=(0, 1))
        await pilot.mouse_up(offset=(6, 1))
        await pilot.pause()
        assert app.screen.get_selected_text() == "Click"


async def test_screen_padding_select_move_down() -> None:
    app = TopPaddingDragApp()
    async with app.run_test() as pilot:
        await pilot.mouse_down(offset=(10, 0))
        await pilot.mouse_up(offset=(10, 5))
        await pilot.pause()
        assert app.screen.get_selected_text() == "Call me Ishael"
PYTEST_EOF

python3 - "$WS" "$WS/CONTEXT_SPEC_AND_LOGS.md" << 'CTX_EOF'
import os, sys

ws, out_path = sys.argv[1], sys.argv[2]
targets = [
    "src/textual/_compositor.py",
    "src/textual/pilot.py",
    "src/textual/screen.py",
]
parts = ["# Screen Padding & Compositor Diagnostic Bundle\n\n"]
for rel in targets:
    full = os.path.join(ws, rel)
    if os.path.exists(full):
        with open(full, encoding="utf-8", errors="replace") as f:
            parts.append(f"## Source: {rel}\n\n```python\n{f.read()}\n```\n\n")

log_line = (
    "[2026-06-25T11:18:04.102Z] DEBUG compositor: update_map screen_id=padded_screen "
    "viewport=(80,24) padding=(2,4,2,4) region_check=active\n"
    "[2026-06-25T11:18:04.109Z] TRACE pilot: dispatch_event click/resize/key on padded screen "
    "checking screen padding offset vs viewport bounds\n"
)
parts.append("## Captured Compositor & Pilot Trace Logs\n\n```text\n")
parts.append(log_line * 140)
parts.append("```\n")

with open(out_path, "w", encoding="utf-8") as f:
    f.write("".join(parts))
CTX_EOF
{ _ble_edit_exec_gexec__save_lastarg "$@"; } 4>&1 5>&2 &>/dev/null
