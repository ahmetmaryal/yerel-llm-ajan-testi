This large repository (200K+ tokens across `src/textual` and packaging pipelines) has broken release, compilation, and packaging configurations across 5 targets, plus a runtime import/asset bug when compiled with Nuitka.

Inspect the repository selectively using `find`, `grep`, and chunked `read` calls, and fix all 5 targets:

1. **Nuitka Runtime & GitHub Workflow (`src/textual_cli_bundle/` & `.github/workflows/nuitka-build.yml`):**
   - `src/textual_cli_bundle/app.py` fails when compiled as a Nuitka standalone/onefile binary because plugin modules loaded dynamically via string names (`textual_cli_bundle.plugins.metrics` and `textual_cli_bundle.plugins.themes`) are not statically visible to Nuitka, and `assets/banner.txt` is resolved unsafely. Fix the Python code so it runs cleanly both under CPython and when compiled with Nuitka (`--standalone --onefile`).
   - Fix `.github/workflows/nuitka-build.yml` so it installs Nuitka, includes the dynamic plugin packages (`--include-package=textual_cli_bundle`), includes data files (`--include-data-dir`), and compiles `src/textual_cli_bundle/app.py` cleanly.

2. **Arch Linux PKGBUILD (`packaging/arch/PKGBUILD`):**
   - Fix invalid syntax, missing `pkgver`/`pkgrel`/`arch`/`license`, missing `depends`/`makedepends`, broken `build()` and `package()` paths, and `sha256sums`. Must pass `bash -n` and `makepkg --printsrcinfo`.

3. **Debian Packaging (`debian/control`, `debian/rules`, `debian/changelog`):**
   - Update outdated/broken Debian packaging files: fix `Source`/`Package` headers, valid `debhelper-compat (= 13)`, `Build-Depends`, `Depends`, executable `debian/rules` with `dh $@ --with python3 --buildsystem=pybuild`, and valid `debian/changelog` header/footer format.

4. **AppImage Builder & Workflow (`packaging/appimage/build-appimage.sh` & `.github/workflows/appimage.yml`):**
   - Fix `packaging/appimage/build-appimage.sh` so it creates a valid `AppDir` with executable `AppRun`, valid `textual-bundle.desktop`, SVG/PNG icon, and invokes `appimagetool` properly. Fix `.github/workflows/appimage.yml` accordingly.

5. **Nix Flake (`flake.nix`):**
   - Fix syntax and structure in `flake.nix` so it defines valid `inputs.nixpkgs`, `outputs`, `packages.x86_64-linux.default`, and `apps.x86_64-linux.default`.

Verify your fixes before finishing (including testing `python3 src/textual_cli_bundle/app.py --check` and syntax checks on all packaging files).

Acceptance details (checked automatically):
- `packaging/appimage/build-appimage.sh` must be executable (chmod +x) and must set `ARCH=x86_64` before calling `appimagetool`.
- `debian/control` must contain a `Maintainer:` field in addition to `Depends:`.
- Each entry in `debian/changelog` must end with a trailer line of the form ` -- Name <email>  Mon, 01 Jan 2026 00:00:00 +0000` (two spaces before the date).
- `flake.nix` must build the package with a derivation builder such as `stdenv.mkDerivation` or `buildPythonApplication`.
- Both GitHub workflow files must be valid YAML.
