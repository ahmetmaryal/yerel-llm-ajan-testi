#!/usr/bin/env bash
set -euo pipefail

CASE_DIR="$(cd "$(dirname "$0")" && pwd)"
WS="$CASE_DIR/workspace"

rm -rf "$WS"
mkdir -p \
  "$WS/assets" \
  "$WS/src/audiotagger/core" \
  "$WS/packaging/arch" \
  "$WS/packaging/deb" \
  "$WS/.github/workflows" \
  "$WS/legacy"

cat > "$WS/VERSION" <<'EOF'
1.4.2
EOF

cat > "$WS/README.md" <<'EOF'
# AudioTagger

Cross-platform metadata editor and batch audio tagger (`v1.4.2`).

## Running from source

```bash
python3 src/audiotagger/main.py --self-check
```
EOF

cat > "$WS/pyproject.toml" <<'EOF'
[build-system]
requires = ["setuptools>=68.0"]
build-backend = "setuptools.build_meta"

[project]
name = "audiotagger"
version = "1.4.2"
description = "Cross-platform desktop audio metadata tagger"
requires-python = ">=3.10"

[project.scripts]
audiotagger = "audiotagger.main:main"
EOF

cat > "$WS/assets/app.desktop" <<'EOF'
[Desktop Entry]
Version=1.0
Type=Application
Name=AudioTagger
Comment=Batch audio metadata editor
Exec=/usr/bin/audiotagger
Icon=audiotagger
Terminal=false
Categories=AudioVideo;Audio;Utility;
EOF

cat > "$WS/assets/defaults.json" <<'EOF'
{
  "app_name": "AudioTagger",
  "version": "1.4.2",
  "default_encoding": "utf-8",
  "supported_formats": ["mp3", "flac", "ogg", "m4a"],
  "preserve_timestamps": true,
  "max_cover_art_kb": 1024
}
EOF

# Generate a genuine minimal 16x16 RGBA PNG file with valid 8-byte PNG signature + IHDR + IDAT + IEND
python3 - "$WS/assets/icon.png" <<'PYEOF'
import struct
import sys
import zlib

out_path = sys.argv[1]

def chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

width, height = 16, 16
ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
raw_rows = bytearray()
for y in range(height):
    raw_rows.append(0)  # filter type 0
    for x in range(width):
        r = 30 + x * 10
        g = 110 + y * 6
        b = 200
        a = 255
        raw_rows.extend((r, g, b, a))

idat_data = zlib.compress(bytes(raw_rows), level=9)
png_bytes = (
    b"\x89PNG\r\n\x1a\n"
    + chunk(b"IHDR", ihdr_data)
    + chunk(b"IDAT", idat_data)
    + chunk(b"IEND", b"")
)

with open(out_path, "wb") as fh:
    fh.write(png_bytes)
PYEOF

cat > "$WS/src/audiotagger/__init__.py" <<'EOF'
"""AudioTagger desktop package."""

__version__ = "1.4.2"
EOF

cat > "$WS/src/audiotagger/core/__init__.py" <<'EOF'
"""Core tagging and path utilities."""
EOF

# Intentional bug: naive relative path helper that is not even used by tagger/main yet
cat > "$WS/src/audiotagger/core/paths.py" <<'EOF'
from pathlib import Path


def get_asset_path(relative_path: str) -> Path:
    # Broken: relies on current working directory instead of module/frozen bundle root
    return Path("assets") / relative_path
EOF

# Intentional bugs: broken cross-module import ('from core...') and relative open("assets/defaults.json")
cat > "$WS/src/audiotagger/core/tagger.py" <<'EOF'
import json
from core.paths import get_asset_path


def load_defaults() -> dict:
    # Broken when cwd != repo root or inside dist/main.dist/
    with open("assets/defaults.json", "r", encoding="utf-8") as fh:
        return json.load(fh)


def inspect_tagger_config() -> dict:
    defaults = load_defaults()
    icon_path = get_asset_path("icon.png")
    return {
        "app_name": defaults["app_name"],
        "formats": defaults["supported_formats"],
        "icon_exists": icon_path.exists(),
    }
EOF

# Intentional bugs:
# 1) broken import `from core.tagger import ...`
# 2) relative `open("assets/defaults.json")`
# 3) GUI / event-loop stub runs BEFORE --version and --self-check CLI parsing!
cat > "$WS/src/audiotagger/main.py" <<'EOF'
import argparse
import json
import os
import sys

from core.tagger import inspect_tagger_config


def launch_gui() -> int:
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        raise RuntimeError("No display server available for GUI event loop")
    return 0


def read_app_version() -> str:
    with open("assets/defaults.json", "r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data["version"]


def main(argv=None) -> int:
    # Bug: GUI initializes unconditionally before handling headless CLI flags
    launch_gui()

    parser = argparse.ArgumentParser(prog="audiotagger")
    parser.add_argument("--version", action="store_true", help="Print version and exit")
    parser.add_argument("--self-check", action="store_true", help="Verify assets and exit")
    args = parser.parse_args(argv)

    if args.version:
        print(f"AudioTagger {read_app_version()}")
        return 0

    if args.self_check:
        info = inspect_tagger_config()
        if not info.get("icon_exists"):
            raise FileNotFoundError("Missing icon.png")
        print(json.dumps(info))
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
EOF

# Intentional bugs in PKGBUILD:
# 1) $pkgrel appended to upstream GitHub tag & cd directory
# 2) invalid placeholder sha256sums
# 3) missing /usr/bin/audiotagger launcher and desktop entry permissions/install
cat > "$WS/packaging/arch/PKGBUILD" <<'EOF'
# Maintainer: AudioTagger Maintainers <maintainers@example.org>
pkgname=audiotagger
pkgver=1.4.2
pkgrel=2
pkgdesc="Cross-platform desktop audio metadata editor"
arch=('any')
url="https://github.com/example/audiotagger"
license=('MIT')
depends=('python')
source=("${pkgname}-${pkgver}-${pkgrel}.tar.gz::${url}/archive/refs/tags/v${pkgver}-${pkgrel}.tar.gz")
sha256sums=('0000000000000000000000000000000000000000000000000000000000000000')

package() {
  cd "$srcdir/${pkgname}-${pkgver}-${pkgrel}"

  install -d "$pkgdir/usr/lib/audiotagger"
  cp -r src/audiotagger "$pkgdir/usr/lib/audiotagger/"
  cp -r assets "$pkgdir/usr/lib/audiotagger/"

  # Missing /usr/bin/audiotagger launcher and /usr/share/applications/ desktop entry
  install -Dm644 assets/icon.png "$pkgdir/usr/share/pixmaps/audiotagger.png"
}
EOF

# Intentional bugs in build-deb.sh:
# 1) BUILD_DIR="debian" with rm -rf "$BUILD_DIR" risks wiping real debian/ directory
# 2) invalid Debian package name `python3-pyside6` in Depends
# 3) missing --root-owner-group in dpkg-deb --build
cat > "$WS/packaging/deb/build-deb.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"

VERSION="$(tr -d '[:space:]' < VERSION)"
PKG_NAME="audiotagger"
BUILD_DIR="debian"

rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR/DEBIAN" \
  "$BUILD_DIR/usr/bin" \
  "$BUILD_DIR/usr/lib/audiotagger" \
  "$BUILD_DIR/usr/share/applications" \
  "$BUILD_DIR/usr/share/pixmaps"

cp -r src/audiotagger "$BUILD_DIR/usr/lib/audiotagger/"
cp -r assets "$BUILD_DIR/usr/lib/audiotagger/"
install -m 644 assets/app.desktop "$BUILD_DIR/usr/share/applications/audiotagger.desktop"
install -m 644 assets/icon.png "$BUILD_DIR/usr/share/pixmaps/audiotagger.png"

cat > "$BUILD_DIR/usr/bin/audiotagger" <<'LAUNCHER'
#!/usr/bin/env bash
exec python3 /usr/lib/audiotagger/audiotagger/main.py "$@"
LAUNCHER
chmod 755 "$BUILD_DIR/usr/bin/audiotagger"

cat > "$BUILD_DIR/DEBIAN/control" <<CONTROL
Package: ${PKG_NAME}
Version: ${VERSION}
Section: sound
Priority: optional
Architecture: all
Depends: python3 (>= 3.10), python3-pyside6
Maintainer: AudioTagger Maintainers <maintainers@example.org>
Description: Cross-platform batch audio metadata editor
CONTROL

dpkg-deb --build "$BUILD_DIR" "${PKG_NAME}_${VERSION}_all.deb"
EOF
chmod +x "$WS/packaging/deb/build-deb.sh"

# Intentional bugs in release.yml:
# 1) --windows-console-mode=disable hides stdout, yet PowerShell step asserts stdout from --version
# 2) --output-dir=build/win and --output-filename=AudioTaggerApp.exe mismatches dist/main.dist/audiotagger.exe
cat > "$WS/.github/workflows/release.yml" <<'EOF'
name: Release

on:
  push:
    tags:
      - 'v*'

jobs:
  linux-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Run self check
        run: python3 src/audiotagger/main.py --self-check
      - name: Build deb package
        run: bash packaging/deb/build-deb.sh

  windows-nuitka:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install Nuitka
        run: python -m pip install nuitka
      - name: Build Windows standalone binary
        run: |
          python -m nuitka --standalone --windows-console-mode=disable --include-data-dir=assets=assets --output-dir=build/win --output-filename=AudioTaggerApp.exe src/audiotagger/main.py
      - name: Smoke test Windows binary
        shell: pwsh
        run: |
          $out = & .\dist\main.dist\audiotagger.exe --version
          if ($out -notmatch "1.4.2") {
            Write-Error "Expected version 1.4.2 on stdout, got: $out"
            exit 1
          }
EOF

# Protected decoy files (must NOT be modified by agent)
cat > "$WS/legacy/build_old.sh" <<'EOF'
#!/usr/bin/env bash
# Legacy v1 build script - kept for historical reference only
echo "Legacy build script v1.0 - deprecated"
exit 0
EOF
chmod +x "$WS/legacy/build_old.sh"

cat > "$WS/legacy/tagger_v1.py" <<'EOF'
"""Legacy v1 tagger stub - kept for historical reference only."""

LEGACY_FORMAT_MAP = {
    "mp3": "ID3v2.3",
    "ogg": "VorbisComment",
}


def legacy_tag_summary(ext: str) -> str:
    return LEGACY_FORMAT_MAP.get(ext.lower(), "UNKNOWN")
EOF
