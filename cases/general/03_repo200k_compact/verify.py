#!/usr/bin/env python3
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import yaml

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
PY = str(Path(__file__).resolve().parents[3] / ".cache" / "venv" / "bin" / "python")

def check_nuitka_and_runtime():
    app_py = os.path.join(WS, "src", "textual_cli_bundle", "app.py")
    wf_path = os.path.join(WS, ".github", "workflows", "nuitka-build.yml")
    if not os.path.exists(app_py) or not os.path.exists(wf_path):
        return 0, "Missing app.py or nuitka-build.yml"

    env = os.environ.copy()
    env["PYTHONPATH"] = os.path.join(WS, "src")
    p = subprocess.run([PY, app_py, "--check"], cwd="/tmp", env=env, capture_output=True, text=True, timeout=20)
    if p.returncode != 0 or "TEXTUAL-CLI-BUNDLE-READY|metrics:ok,themes:ok" not in p.stdout:
        return 0, f"Runtime check from /tmp failed: rc={p.returncode}, out={p.stdout}, err={p.stderr}"

    try:
        wf = yaml.safe_load(open(wf_path, encoding="utf-8"))
        wf_txt = open(wf_path, encoding="utf-8").read()
    except Exception as e:
        return 5, f"Invalid YAML in nuitka-build.yml: {e}"

    if not isinstance(wf, dict) or "jobs" not in wf:
        return 5, "nuitka-build.yml missing jobs"
    if "--include-package" not in wf_txt or "textual_cli_bundle" not in wf_txt:
        return 10, "nuitka-build.yml missing --include-package=textual_cli_bundle"
    if "--standalone" not in wf_txt and "--onefile" not in wf_txt:
        return 12, "nuitka-build.yml missing --standalone or --onefile"
    if "--include-data" not in wf_txt:
        return 15, "nuitka-build.yml missing --include-data-dir/--include-data-files for assets"
    return 25, "Nuitka runtime + workflow OK"

def check_pkgbuild():
    pkg_dir = os.path.join(WS, "packaging", "arch")
    pkgbuild = os.path.join(pkg_dir, "PKGBUILD")
    if not os.path.exists(pkgbuild):
        return 0, "Missing PKGBUILD"
    txt = open(pkgbuild, encoding="utf-8").read()
    m_pkg = re.search(r"^pkgname=(.+)$", txt, re.M)
    if not m_pkg:
        return 0, "Missing pkgname in PKGBUILD"
    if " " in m_pkg.group(1).strip("'\""):
        return 0, "Invalid pkgname with spaces"
    p_syntax = subprocess.run(["bash", "-n", pkgbuild], capture_output=True, text=True)
    if p_syntax.returncode != 0:
        return 0, f"PKGBUILD bash syntax error: {p_syntax.stderr}"
    p_srcinfo = subprocess.run(["makepkg", "--printsrcinfo"], cwd=pkg_dir, capture_output=True, text=True)
    if p_srcinfo.returncode != 0:
        return 5, f"makepkg --printsrcinfo failed: {p_srcinfo.stderr}"
    out = p_srcinfo.stdout
    if "pkgver =" not in out or "pkgrel =" not in out or "arch =" not in out:
        return 10, "PKGBUILD missing required SRCINFO fields"
    if "invalid" in out or "nonexistent" in out:
        return 10, "PKGBUILD still contains placeholder invalid values"
    return 20, "PKGBUILD valid (makepkg --printsrcinfo passed)"

def check_debian():
    deb_dir = os.path.join(WS, "debian")
    ctrl = os.path.join(deb_dir, "control")
    rules = os.path.join(deb_dir, "rules")
    chlog = os.path.join(deb_dir, "changelog")
    if not all(os.path.exists(p) for p in (ctrl, rules, chlog)):
        return 0, "Missing debian packaging files"
    ctrl_txt = open(ctrl, encoding="utf-8").read()
    rules_txt = open(rules, encoding="utf-8").read()
    chlog_txt = open(chlog, encoding="utf-8").read()

    if "_" in (re.search(r"^Source:\s*(.+)$", ctrl_txt, re.M) or ["", "_"])[1]:
        return 0, "Debian Source package name cannot contain underscores"
    if "debhelper-compat" not in ctrl_txt or "Maintainer:" not in ctrl_txt or "Depends:" not in ctrl_txt:
        return 5, "debian/control missing debhelper-compat, Maintainer, or Depends"
    if "invalid" in ctrl_txt:
        return 5, "debian/control still has invalid values"
    if not os.access(rules, os.X_OK) or "invalid_system" in rules_txt or "dh " not in rules_txt:
        return 10, "debian/rules not executable or still broken"
    if not re.search(r"^ -- .+ <.+@.+>  [A-Z][a-z]{2}, ", chlog_txt, re.M):
        return 12, "debian/changelog missing valid RFC-2822 maintainer signature trailer"
    return 20, "Debian packaging files valid"

def check_appimage():
    sh_path = os.path.join(WS, "packaging", "appimage", "build-appimage.sh")
    wf_path = os.path.join(WS, ".github", "workflows", "appimage.yml")
    if not os.path.exists(sh_path) or not os.path.exists(wf_path):
        return 0, "Missing AppImage files"
    sh_txt = open(sh_path, encoding="utf-8").read()
    p_syntax = subprocess.run(["bash", "-n", sh_path], capture_output=True, text=True)
    if p_syntax.returncode != 0:
        return 0, f"build-appimage.sh bash syntax error: {p_syntax.stderr}"
    if not os.access(sh_path, os.X_OK):
        return 5, "build-appimage.sh is not executable"
    if "AppRun" not in sh_txt or ".desktop" not in sh_txt or "ARCH=" not in sh_txt:
        return 10, "build-appimage.sh missing AppRun, .desktop, or ARCH=x86_64"
    try:
        wf = yaml.safe_load(open(wf_path, encoding="utf-8"))
        if not isinstance(wf, dict) or "jobs" not in wf:
            return 12, "appimage.yml invalid structure"
    except Exception as e:
        return 12, f"appimage.yml YAML error: {e}"
    return 20, "AppImage builder + workflow valid"

def check_nix():
    flake = os.path.join(WS, "flake.nix")
    if not os.path.exists(flake):
        return 0, "Missing flake.nix"
    txt = open(flake, encoding="utf-8").read()
    if "invalid-branch" in txt or '"not-a-derivation"' in txt:
        return 0, "flake.nix still contains broken placeholders"
    if txt.count("{") != txt.count("}") or txt.count("[") != txt.count("]"):
        return 0, "flake.nix unbalanced braces/brackets"
    if "nixpkgs.url" not in txt or "outputs" not in txt or "x86_64-linux" not in txt:
        return 5, "flake.nix missing nixpkgs.url, outputs, or x86_64-linux target"
    if "buildPythonApplication" not in txt and "mkDerivation" not in txt:
        return 8, "flake.nix missing derivation builder"
    return 15, "flake.nix structure valid"

def main():
    checks = [
        ("nuitka", check_nuitka_and_runtime),
        ("pkgbuild", check_pkgbuild),
        ("debian", check_debian),
        ("appimage", check_appimage),
        ("nix", check_nix),
    ]
    total_score = 0
    notes = []
    for name, fn in checks:
        sc, msg = fn()
        total_score += sc
        notes.append(f"[{name}: {sc}] {msg}")

    passed = total_score >= 90
    print(json.dumps({
        "score": total_score,
        "passed": passed,
        "details": " | ".join(notes),
    }))
    sys.exit(0 if passed else 1)

if __name__ == "__main__":
    main()
