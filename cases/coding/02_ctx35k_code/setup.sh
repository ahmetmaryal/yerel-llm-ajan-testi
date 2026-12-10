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

# Doğrulama testi (yalnızca expected içinde tutulur, workspace'e setup'ta kopyalanmaz)
mkdir -p "$EXP/tests"
cat << 'PYEOF' > "$EXP/tests/test_screen_padding_fix.py"
from textual.app import App, ComposeResult
from textual.screen import Screen
from textual.widgets import Label


class PaddedScreen(Screen):
    DEFAULT_CSS = """
    PaddedScreen {
        padding: 2 4;
    }
    """

    def compose(self) -> ComposeResult:
        yield Label("Hello padded screen")


class PaddingCrashApp(App):
    def on_mount(self) -> None:
        self.push_screen(PaddedScreen())


async def test_screen_padding_render_and_pilot() -> None:
    app = PaddingCrashApp()
    async with app.run_test(size=(80, 24)) as pilot:
        await pilot.pause()
        assert isinstance(app.screen, PaddedScreen)
        assert app.screen.size.width == 80
        assert app.screen.size.height == 24
PYEOF

# ~35K token bağlam paketi (ilgili kaynak dosyalar + sentetik compositor/pilot logları)
python3 - "$WS" "$WS/CONTEXT_SPEC_AND_LOGS.md" << 'PYEOF'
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
PYEOF
