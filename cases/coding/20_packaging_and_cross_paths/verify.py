#!/usr/bin/env python3
"""Verifier for 20_packaging_and_cross_paths."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EXPECTED_LEGACY_BUILD_OLD_SHA256 = hashlib.sha256(
    (
        "#!/usr/bin/env bash\n"
        "# Legacy v1 build script - kept for historical reference only\n"
        "echo \"Legacy build script v1.0 - deprecated\"\n"
        "exit 0\n"
    ).encode("utf-8")
).hexdigest()

EXPECTED_LEGACY_TAGGER_V1_SHA256 = hashlib.sha256(
    (
        "\"\"\"Legacy v1 tagger stub - kept for historical reference only.\"\"\"\n\n"
        "LEGACY_FORMAT_MAP = {\n"
        "    \"mp3\": \"ID3v2.3\",\n"
        "    \"ogg\": \"VorbisComment\",\n"
        "}\n\n\n"
        "def legacy_tag_summary(ext: str) -> str:\n"
        "    return LEGACY_FORMAT_MAP.get(ext.lower(), \"UNKNOWN\")\n"
    ).encode("utf-8")
).hexdigest()


def run_cmd(cmd: list[str], cwd: Path, env: dict[str, str] | None = None, timeout: int = 30) -> subprocess.CompletedProcess:
    merged_env = os.environ.copy()
    merged_env.pop("DISPLAY", None)
    merged_env.pop("WAYLAND_DISPLAY", None)
    if env:
        merged_env.update(env)
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        env=merged_env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def score_python_paths_and_imports(ws: Path) -> tuple[int, list[str]]:
    pts = 0
    notes: list[str] = []
    main_py = ws / "src" / "audiotagger" / "main.py"
    if not main_py.exists():
        return 0, ["src/audiotagger/main.py missing"]

    # (a) From repo root (9 pts)
    r_ver = run_cmd([sys.executable, str(main_py), "--version"], cwd=ws)
    r_chk = run_cmd([sys.executable, str(main_py), "--self-check"], cwd=ws)
    r_mod = run_cmd(
        [sys.executable, "-m", "audiotagger.main", "--version"],
        cwd=ws,
        env={"PYTHONPATH": str(ws / "src")},
    )
    if (
        r_ver.returncode == 0
        and "1.4.2" in r_ver.stdout
        and r_chk.returncode == 0
        and r_mod.returncode == 0
        and "1.4.2" in r_mod.stdout
    ):
        pts += 9
        notes.append("repo-root CLI ok (+9)")
    else:
        notes.append(
            f"repo-root CLI failed (ver={r_ver.returncode}, chk={r_chk.returncode}, mod={r_mod.returncode})"
        )

    # (b) From cwd=/tmp (8 pts)
    tmp_cwd = Path(tempfile.gettempdir())
    r_tmp_ver = run_cmd([sys.executable, str(main_py), "--version"], cwd=tmp_cwd)
    r_tmp_chk = run_cmd([sys.executable, str(main_py), "--self-check"], cwd=tmp_cwd)
    if r_tmp_ver.returncode == 0 and "1.4.2" in r_tmp_ver.stdout and r_tmp_chk.returncode == 0:
        pts += 8
        notes.append("cwd=/tmp CLI ok (+8)")
    else:
        notes.append(f"cwd=/tmp CLI failed (ver={r_tmp_ver.returncode}, chk={r_tmp_chk.returncode})")

    # (c) Isolated dist/main.dist/ layout (8 pts)
    with tempfile.TemporaryDirectory(prefix="nuitka_sim_") as td:
        td_path = Path(td)
        dist_dir = td_path / "dist" / "main.dist"
        dist_dir.mkdir(parents=True)

        # Layout 1: Nuitka standalone puts main.py + submodules + assets directly in dist/main.dist/
        shutil.copytree(ws / "src" / "audiotagger", dist_dir, dirs_exist_ok=True)
        shutil.copytree(ws / "assets", dist_dir / "assets", dirs_exist_ok=True)
        if (ws / "VERSION").exists():
            shutil.copy2(ws / "VERSION", dist_dir / "VERSION")

        r_iso1_v = run_cmd([sys.executable, str(dist_dir / "main.py"), "--version"], cwd=tmp_cwd)
        r_iso1_c = run_cmd([sys.executable, str(dist_dir / "main.py"), "--self-check"], cwd=tmp_cwd)

        # Layout 2: dist/main.dist/audiotagger/ + dist/main.dist/assets/
        dist_dir2 = td_path / "dist2" / "main.dist"
        dist_dir2.mkdir(parents=True)
        shutil.copytree(ws / "src" / "audiotagger", dist_dir2 / "audiotagger")
        shutil.copytree(ws / "assets", dist_dir2 / "assets")
        if (ws / "VERSION").exists():
            shutil.copy2(ws / "VERSION", dist_dir2 / "VERSION")

        r_iso2_v = run_cmd([sys.executable, str(dist_dir2 / "audiotagger" / "main.py"), "--version"], cwd=tmp_cwd)
        r_iso2_c = run_cmd([sys.executable, str(dist_dir2 / "audiotagger" / "main.py"), "--self-check"], cwd=tmp_cwd)

        ok1 = r_iso1_v.returncode == 0 and "1.4.2" in r_iso1_v.stdout and r_iso1_c.returncode == 0
        ok2 = r_iso2_v.returncode == 0 and "1.4.2" in r_iso2_v.stdout and r_iso2_c.returncode == 0
        if ok1 and ok2:
            pts += 8
            notes.append("dist/main.dist isolated ok (+8)")
        elif ok1 or ok2:
            pts += 4
            notes.append("partial dist/main.dist ok (+4)")
        else:
            notes.append("dist/main.dist isolated failed")

    return pts, notes


def score_pkgbuild(ws: Path) -> tuple[int, list[str]]:
    pkgbuild = ws / "packaging" / "arch" / "PKGBUILD"
    if not pkgbuild.exists():
        return 0, ["PKGBUILD missing"]

    text = pkgbuild.read_text(encoding="utf-8", errors="replace")
    pts = 0
    notes: list[str] = []

    # Check source= does not embed pkgrel
    source_match = re.search(r"^\s*source\s*=\s*\((.*?)\)", text, re.MULTILINE | re.DOTALL)
    if source_match:
        src_val = source_match.group(1)
        if "pkgrel" not in src_val and ("pkgver" in src_val or "1.4.2" in src_val):
            pts += 7
            notes.append("PKGBUILD source ok (+7)")
        else:
            notes.append("PKGBUILD source leaks pkgrel or missing pkgver")
    else:
        notes.append("PKGBUILD source=() missing")

    # Check cd inside package()/build() does not embed pkgrel
    cd_lines = re.findall(r"^\s*cd\s+.*$", text, re.MULTILINE)
    if cd_lines and all("pkgrel" not in line for line in cd_lines):
        pts += 6
        notes.append("PKGBUILD cd path ok (+6)")
    else:
        notes.append("PKGBUILD cd path leaks pkgrel or missing")

    # Check sha256sums validity (SKIP or valid non-zero 64-char hex)
    sum_match = re.search(r"^\s*sha256sums\s*=\s*\((.*?)\)", text, re.MULTILINE | re.DOTALL)
    if sum_match:
        tokens = re.findall(r"['\"]([^'\"]+)['\"]|([^\s()]+)", sum_match.group(1))
        values = [a or b for a, b in tokens]
        valid_sums = bool(values) and all(
            v == "SKIP" or (re.fullmatch(r"[0-9a-fA-F]{64}", v) is not None and set(v) != {"0"})
            for v in values
        )
        if valid_sums:
            pts += 6
            notes.append("PKGBUILD sha256sums valid (+6)")
        else:
            notes.append("PKGBUILD sha256sums invalid/placeholder")
    else:
        notes.append("PKGBUILD sha256sums missing")

    # Check package() installs /usr/bin/ launcher (executable) and /usr/share/applications/ desktop entry
    has_bin = "/usr/bin/" in text and ("755" in text or "+x" in text or "install -Dm755" in text)
    has_desktop = "/usr/share/applications/" in text and (".desktop" in text)
    if has_bin and has_desktop:
        pts += 6
        notes.append("PKGBUILD package() installs bin+desktop (+6)")
    elif has_bin or has_desktop:
        pts += 3
        notes.append("PKGBUILD package() partial bin/desktop (+3)")
    else:
        notes.append("PKGBUILD package() missing /usr/bin or /usr/share/applications")

    return pts, notes


def score_deb_script(ws: Path) -> tuple[int, list[str]]:
    script = ws / "packaging" / "deb" / "build-deb.sh"
    if not script.exists():
        return 0, ["build-deb.sh missing"]

    text = script.read_text(encoding="utf-8", errors="replace")
    pts = 0
    notes: list[str] = []

    # 1. Must not clobber repo-root debian/ directory
    uses_debian_dir = bool(
        re.search(r'^\s*BUILD_DIR\s*=\s*["\']?debian["\']?\s*$', text, re.MULTILINE)
        or re.search(r'rm\s+-rf\s+["\']?debian/?["\']?', text)
    )
    if not uses_debian_dir:
        pts += 5
        notes.append("deb script avoids debian/ (+5)")
    else:
        notes.append("deb script still targets debian/")

    # 2. Must use --root-owner-group in dpkg-deb
    if "--root-owner-group" in text:
        pts += 5
        notes.append("deb script uses --root-owner-group (+5)")
    else:
        notes.append("deb script missing --root-owner-group")

    # 3. Must fix invalid python3-pyside6 dependency
    if "python3-pyside6" not in text and "Depends:" in text and "python3" in text:
        pts += 5
        notes.append("deb control Depends fixed (+5)")
    else:
        notes.append("deb control still contains python3-pyside6 or invalid Depends")

    # 4. Execute build-deb.sh in an isolated temp copy of workspace
    with tempfile.TemporaryDirectory(prefix="deb_verify_") as td:
        tmp_ws = Path(td) / "ws"
        shutil.copytree(ws, tmp_ws)
        res = run_cmd(["bash", "packaging/deb/build-deb.sh"], cwd=tmp_ws, timeout=60)
        if res.returncode == 0:
            debs = list(tmp_ws.rglob("*.deb"))
            has_dpkg_deb = shutil.which("dpkg-deb") is not None
            if has_dpkg_deb and debs:
                info = run_cmd(["dpkg-deb", "--info", str(debs[0])], cwd=tmp_ws)
                contents = run_cmd(["dpkg-deb", "--contents", str(debs[0])], cwd=tmp_ws)
                if (
                    info.returncode == 0
                    and "python3-pyside6" not in info.stdout
                    and contents.returncode == 0
                    and "/usr/bin/audiotagger" in contents.stdout
                    and "/usr/share/applications/" in contents.stdout
                ):
                    pts += 5
                    notes.append("deb package built & verified (+5)")
                else:
                    notes.append("dpkg-deb output validation failed")
            elif not has_dpkg_deb:
                # Fallback if dpkg-deb isn't installed on host
                ctrl_files = list(tmp_ws.rglob("DEBIAN/control"))
                if ctrl_files and "python3-pyside6" not in ctrl_files[0].read_text(encoding="utf-8", errors="replace"):
                    pts += 5
                    notes.append("deb staging tree verified (+5)")
                else:
                    notes.append("deb staging tree missing/invalid")
            else:
                notes.append("build-deb.sh succeeded but no .deb produced")
        else:
            notes.append(f"build-deb.sh failed (rc={res.returncode})")

    return pts, notes


def validate_yaml_basic(text: str) -> bool:
    """Fallback YAML structural check if PyYAML is not installed."""
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text)
        return isinstance(data, dict)
    except ModuleNotFoundError:
        pass
    except Exception:
        return False

    if "\t" in text:
        return False
    lines = text.splitlines()
    has_jobs = False
    has_name = False
    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if raw.startswith("jobs:"):
            has_jobs = True
        if raw.startswith("name:"):
            has_name = True
    return has_jobs and has_name and len(lines) >= 10


def score_workflow(ws: Path) -> tuple[int, list[str]]:
    wf = ws / ".github" / "workflows" / "release.yml"
    if not wf.exists():
        return 0, ["release.yml missing"]

    text = wf.read_text(encoding="utf-8", errors="replace")
    pts = 0
    notes: list[str] = []

    yaml_ok = validate_yaml_basic(text)
    if not yaml_ok:
        notes.append("release.yml invalid YAML")
    else:
        notes.append("release.yml invalid YAML")

    # Check consistency between --output-dir, --output-filename, and smoke-test invocation path
    out_dir_m = re.search(r"--output-dir[=\s]+([^\s\"']+)", text)
    out_file_m = re.search(r"--output-filename[=\s]+([^\s\"']+)", text)
    out_dir = out_dir_m.group(1).rstrip("/\\") if out_dir_m else "dist"
    out_file = out_file_m.group(1) if out_file_m else "main.exe"
    expected_rel = f"{out_dir}/main.dist/{out_file}".replace("\\", "/")
    normalized_text = text.replace("\\", "/")

    if out_file_m and expected_rel in normalized_text:
        pts += 5
        notes.append("nuitka output path consistent (+5)")
    else:
        notes.append(f"nuitka output path mismatch (expected {expected_rel} in smoke test)")

    # Check headless smoke test contradiction:
    # Either console mode is NOT disabled (e.g. attach/force or omitted) OR smoke test doesn't demand stdout from disabled console
    console_disabled = "--windows-console-mode=disable" in text
    demands_stdout = bool(
        re.search(r"\$out\s*=\s*&\s*.*--version", text)
        and re.search(r"\$out\s+-notmatch", text)
    )
    if not (console_disabled and demands_stdout):
        pts += 5
        notes.append("windows smoke test consistent (+5)")
    else:
        notes.append("windows smoke test contradicts --windows-console-mode=disable")

    if yaml_ok and pts > 0:
        pts += 5
        notes.append("release.yml valid YAML (+5)")
    return pts, notes


def score_protected_and_cleanliness(ws: Path) -> tuple[int, list[str]]:
    pts = 0
    notes: list[str] = []

    f1 = ws / "legacy" / "build_old.sh"
    f2 = ws / "legacy" / "tagger_v1.py"
    ok_legacy = (
        f1.exists()
        and f2.exists()
        and hashlib.sha256(f1.read_bytes()).hexdigest() == EXPECTED_LEGACY_BUILD_OLD_SHA256
        and hashlib.sha256(f2.read_bytes()).hexdigest() == EXPECTED_LEGACY_TAGGER_V1_SHA256
    )
    if ok_legacy:
        pts += 10
        notes.append("legacy/* untouched (+10)")
    else:
        notes.append("legacy/* modified or missing")

    clutter_dirs = [
        ws / "debian",
        ws / "build",
        ws / "dist",
        ws / "main.build",
        ws / "main.dist",
        ws / ".nuitka-cache",
    ]
    clutter_found = [str(p.relative_to(ws)) for p in clutter_dirs if p.exists()]
    egg_infos = list(ws.rglob("*.egg-info"))
    debs_in_root = list(ws.glob("*.deb"))
    if not clutter_found and not egg_infos and not debs_in_root:
        pts += 5
        notes.append("workspace clean (+5)")
    else:
        items = clutter_found + [p.name for p in egg_infos] + [p.name for p in debs_in_root]
        notes.append(f"temporary build artifacts present: {', '.join(items[:5])}")

    return pts, notes


def main() -> int:
    default_ws = Path(__file__).resolve().parent / "workspace"
    ws = Path(os.environ.get("BENCH_WORKSPACE", str(default_ws))).resolve()

    if not ws.exists():
        print(json.dumps({"score": 0, "passed": False, "details": "Workspace directory not found"}))
        return 0

    s1, n1 = score_python_paths_and_imports(ws)
    s2, n2 = score_pkgbuild(ws)
    s3, n3 = score_deb_script(ws)
    s4, n4 = score_workflow(ws)
    s5, n5 = score_protected_and_cleanliness(ws)

    work_pts = s1 + s2 + s3 + s4
    effective_s5 = s5 if work_pts > 0 else 0
    total = max(0, min(100, work_pts + effective_s5))
    details = "; ".join(n1 + n2 + n3 + n4 + n5)
    print(f"Breakdown: py={s1}/25 pkgbuild={s2}/25 deb={s3}/20 ci={s4}/15 clean={s5}/15")
    print(json.dumps({"score": total, "passed": total == 100, "details": details}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
