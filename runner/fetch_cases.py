#!/usr/bin/env python3
import os
import subprocess
import sys

CACHE_DIR = os.path.expanduser("~/ai/local-agent-bench/.cache/repos")
os.makedirs(CACHE_DIR, exist_ok=True)

REPOS = {
    "pydantic-ai": "https://github.com/pydantic/pydantic-ai.git",
    "textual": "https://github.com/Textualize/textual.git",
}

def run(cmd, cwd=None):
    return subprocess.check_output(cmd, cwd=cwd, text=True, stderr=subprocess.DEVNULL).strip()

def sync_repo(name, url):
    dest = os.path.join(CACHE_DIR, name)
    if not os.path.exists(dest):
        print(f"[{name}] Klonlanıyor (--depth 50)...")
        subprocess.run(["git", "clone", "--depth", "50", url, dest], check=True)
    else:
        print(f"[{name}] Önbellekte mevcut, güncelleniyor...")
        subprocess.run(["git", "fetch", "--depth", "50", "origin"], cwd=dest, check=True)
    return dest

def find_bugfix_commits(repo_dir, min_src=1, max_src=2):
    log_out = run(["git", "log", "-n", "45", "--pretty=format:%H|%ad|%s", "--date=short"], cwd=repo_dir)
    candidates = []
    for line in log_out.splitlines():
        parts = line.split("|", 2)
        if len(parts) < 3:
            continue
        sha, date_str, msg = parts
        low = msg.lower()
        if not any(k in low for k in ("fix", "bug", "handle", "prevent", "correct")):
            continue
        files = run(["git", "show", "--name-only", "--pretty=format:", sha], cwd=repo_dir).splitlines()
        src_files = [f for f in files if f.endswith(".py") and not f.startswith("tests/") and "/tests/" not in f]
        test_files = [f for f in files if f.endswith(".py") and (f.startswith("tests/") or "/tests/" in f)]
        if min_src <= len(src_files) <= max_src and len(test_files) >= 1:
            candidates.append((sha[:10], date_str, msg, src_files, test_files))
    return candidates

def main():
    for name, url in REPOS.items():
        rdir = sync_repo(name, url)
        print(f"\n=== {name} | Case 01 Adayları (1-2 kaynak dosya + test) ===")
        for sha, dt, msg, srcs, tests in find_bugfix_commits(rdir, 1, 2)[:5]:
            print(f"  {sha} [{dt}] {msg}")
            print(f"    src:  {srcs}")
            print(f"    test: {tests}")

        print(f"\n=== {name} | Case 02 Adayları (3-7 kaynak dosya + test) ===")
        for sha, dt, msg, srcs, tests in find_bugfix_commits(rdir, 3, 7)[:5]:
            print(f"  {sha} [{dt}] {msg}")
            print(f"    src:  {srcs}")
            print(f"    test: {tests}")

if __name__ == "__main__":
    main()
