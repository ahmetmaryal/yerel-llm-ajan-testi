# Task: Cross-Platform Packaging, Path Resolution, and Release Pipeline Fixes for `audiotagger`

Multiple failures have been reported in the multi-module Python desktop application `audiotagger` (version `1.4.2`) during portable packaging and execution from arbitrary working directories. Inspect the existing codebase and permanently resolve all issues listed below.

## Reported Issues and Requirements

1. **Python Asset Paths, Module Imports, and Headless CLI Flags**
   - `src/audiotagger/main.py` and `src/audiotagger/core/tagger.py` open assets such as `assets/defaults.json` using relative paths. Running the application outside the repository root (e.g., `cwd=/tmp`) or inside an isolated `dist/main.dist/` layout mimicking Nuitka `--standalone` output raises `FileNotFoundError`.
   - Cross-module `import` statements currently only work when invoked from inside `src/audiotagger`; they break under `{venv_python} src/audiotagger/main.py`, `{venv_python} -m audiotagger.main`, and isolated `dist/main.dist/` layouts.
   - Use `src/audiotagger/core/paths.py` to implement reliable path resolution across both the development repository layout (`src/audiotagger/...` + `assets/`) and frozen/standalone bundle layouts (`dist/main.dist/` containing the package + `assets/`).
   - In `main.py`, handle `--version` (print version string containing `1.4.2` and exit `0`) and `--self-check` (validate asset files and core tagger configuration and exit `0`) before initializing any GUI or event loop.

2. **Arch Linux `packaging/arch/PKGBUILD` Fixes**
   - The `source` URL and `cd "$srcdir/..."` step currently append `$pkgrel` to the upstream GitHub tag (`v1.4.2`), breaking tarball retrieval and directory extraction. `$pkgrel` is strictly the Arch package release number and must not leak into upstream source URLs or extracted folder names.
   - Replace the invalid placeholder in `sha256sums` with a valid format (`SKIP` or a valid 64-character hex checksum).
   - Ensure `package()` installs an executable launcher at `/usr/bin/audiotagger` (`0755`), the desktop entry at `/usr/share/applications/audiotagger.desktop`, and the application modules/assets properly.

3. **Debian Packaging Script (`packaging/deb/build-deb.sh`) Fixes**
   - The script sets `BUILD_DIR="debian"` and runs `rm -rf "$BUILD_DIR"`, risking clobbering a standard `debian/` directory. Use a safe staging path (e.g., `build/deb`) and clean up temporary staging directories after building.
   - `DEBIAN/control` lists `python3-pyside6`, which does not exist in Debian/Ubuntu repositories; replace it with valid Debian package dependencies (e.g., `python3 (>= 3.10)`).
   - Pass `--root-owner-group` to `dpkg-deb --build` and verify the script builds cleanly.

4. **CI/CD Release Workflow (`.github/workflows/release.yml`)**
   - Maintain valid YAML syntax.
   - The Windows Nuitka build step passes `--windows-console-mode=disable`, while the subsequent PowerShell smoke test expects console stdout from `--version`. Resolve this contradiction and ensure `--output-dir`, `--output-filename`, and `dist/main.dist/...` paths match consistently.

5. **Scope Boundaries and Workspace Hygiene**
   - Do not modify historical reference files under `legacy/`.
   - Do not leave temporary build artifacts (`debian/`, `build/`, `dist/`, `main.build/`, `main.dist/`, `*.egg-info`, `.nuitka-cache`) in the workspace after testing.
   - You may run Python verification commands using `{venv_python}`.
