#!/usr/bin/env bash
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
set -euo pipefail

CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$REPO_ROOT/.cache/repos/textual"
WS="$CASE_DIR/workspace"

rm -rf "$WS"
mkdir -p "$WS"

# 200K+ token gerçek kod tabanını kopyala (.git hariç)
git -C "$REPO" archive 5e5b7ef58b8c5572c13a3ff9027d756623661495 | tar -x -C "$WS"

mkdir -p "$WS/src/textual_cli_bundle/plugins" \
         "$WS/src/textual_cli_bundle/assets" \
         "$WS/.github/workflows" \
         "$WS/packaging/arch" \
         "$WS/packaging/appimage" \
         "$WS/debian"

# 1. Nuitka altında patlayan uygulama + dinamik pluginler
cat << 'PYEOF' > "$WS/src/textual_cli_bundle/__init__.py"
__version__ = "1.4.2"
PYEOF

cat << 'PYEOF' > "$WS/src/textual_cli_bundle/plugins/__init__.py"
# Dynamic plugin namespace
PYEOF

cat << 'PYEOF' > "$WS/src/textual_cli_bundle/plugins/metrics.py"
def run_plugin() -> str:
    return "metrics:ok"
PYEOF

cat << 'PYEOF' > "$WS/src/textual_cli_bundle/plugins/themes.py"
def run_plugin() -> str:
    return "themes:ok"
PYEOF

echo "TEXTUAL-CLI-BUNDLE-READY" > "$WS/src/textual_cli_bundle/assets/banner.txt"

# BOZUK: Dinamik import stringleri Nuitka tarafından izlenemiyor ve asset yolu kırık
cat << 'PYEOF' > "$WS/src/textual_cli_bundle/app.py"
import importlib
import os
import sys

PLUGINS = ["metrics", "themes"]

def load_banner() -> str:
    # Broken relative path assumption that fails in standalone/onefile builds
    p = os.path.join(os.getcwd(), "assets", "banner.txt")
    with open(p, "r", encoding="utf-8") as f:
        return f.read().strip()

def load_plugins() -> list[str]:
    results = []
    for name in PLUGINS:
        mod = importlib.import_module(f"textual_cli_bundle.plugins.{name}")
        results.append(mod.run_plugin())
    return results

def main() -> int:
    banner = load_banner()
    plugins = load_plugins()
    print(f"{banner}|{','.join(plugins)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
PYEOF

# BOZUK GitHub Workflow (Nuitka)
cat << 'YMLEOF' > "$WS/.github/workflows/nuitka-build.yml"
name: Build Nuitka Binary
on: [push]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install nuitka
      # Broken: wrong entry path, missing --standalone/--onefile, missing --include-package and data dir
      - run: python -m nuitka src/app.py -o textual-bundle
YMLEOF

# BOZUK Arch PKGBUILD
cat << 'PKGEOF' > "$WS/packaging/arch/PKGBUILD"
# Maintainer: broken
pkgname=Textual CLI Bundle!
pkgver=
pkgrel=0
arch=(any_invalid)
depends=('python' 'nonexistent-lib-xyz')
source=("git+https://example.com/broken.git")

build() {
  cd "$srcdir/wrong_folder"
  python setup.py build
}

package() {
  cp -r src/* /usr/bin/
}
PKGEOF

# BOZUK Debian dosyaları
cat << 'DEBEOF' > "$WS/debian/control"
Source: textual_cli_bundle
Section: utils
Priority: extra
Build-Depends: debhelper (>= 9)

Package: textual-cli-bundle
Architecture: invalid-arch
Description: Broken control file missing Depends and Maintainer
DEBEOF

cat << 'DEBEOF' > "$WS/debian/rules"
#!/usr/bin/make -f
%:
	dh $@ --buildsystem=invalid_system
DEBEOF
chmod 644 "$WS/debian/rules"

cat << 'DEBEOF' > "$WS/debian/changelog"
textual-cli-bundle (0.1-1) unstable; urgency=low
  * Broken changelog missing signature line and timestamp
DEBEOF

# BOZUK AppImage oluşturucu ve workflow
cat << 'SHEOF' > "$WS/packaging/appimage/build-appimage.sh"
#!/bin/bash
# Broken AppImage builder: missing AppRun, missing .desktop, wrong arch, no icon
mkdir -p AppDir/usr/bin
cp dist/app.bin AppDir/usr/bin/
appimagetool AppDir
SHEOF
chmod 644 "$WS/packaging/appimage/build-appimage.sh"

cat << 'YMLEOF' > "$WS/.github/workflows/appimage.yml"
name: Build AppImage
on: [push]
jobs:
  appimage:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: ./packaging/appimage/build-appimage.sh
YMLEOF

# BOZUK Nix flake
cat << 'NIXEOF' > "$WS/flake.nix"
{
  description = "Broken flake";
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/invalid-branch-name-that-breaks"
  };
  outputs = { self, nixpkgs }: {
    packages.default = "not-a-derivation"
  };
}
NIXEOF
