#!/usr/bin/env python3
"""Etkin profillerin yapilandirma saglik kontrolu."""
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runner"))
from run_bench import parse_engine_metadata  # noqa: E402

prof = json.loads((ROOT / "configs/models/profiles.json").read_text(encoding="utf-8"))
models = json.loads((ROOT / "configs/harness/models.json").read_text(encoding="utf-8"))
port = urlparse(prof.get("base_url", "")).port
found = {}


def walk(x):
    if isinstance(x, dict):
        if "id" in x and "contextWindow" in x:
            found[x["id"]] = x
        for v in x.values():
            walk(v)
    elif isinstance(x, list):
        for v in x:
            walk(v)


walk(models)
provs = models.get("providers", {}) if isinstance(models, dict) else {}
bad = 0
for name, p in prof["profiles"].items():
    if not p.get("enabled"):
        continue
    errs = []
    sp = Path(os.path.expanduser(p.get("start_script", "")))
    em = parse_engine_metadata(str(sp)) if sp.is_file() else {}
    if not sp.is_file():
        errs.append("start_script yok")
    mp = em.get("model_path")
    if not mp or not Path(mp).is_file():
        errs.append("model dosyasi yok")
    m = found.get(p.get("model_id"))
    if m is None:
        errs.append("models.json icinde id yok")
    else:
        if str(m.get("contextWindow")) != str(em.get("max_context")):
            errs.append("contextWindow %s != max_context %s" % (m.get("contextWindow"), em.get("max_context")))
        if (m.get("maxTokens") or 0) < 8192:
            errs.append("maxTokens %s" % m.get("maxTokens"))
    if provs:
        pv = provs.get(p.get("provider"))
        if pv is None:
            errs.append("provider yok: %s" % p.get("provider"))
        elif port and str(port) not in str(pv.get("baseUrl", "")):
            errs.append("baseUrl portu %s degil" % port)
    bad += bool(errs)
    print("%-34s %s" % (name, "ok" if not errs else "HATA: " + "; ".join(errs)))
sys.exit(1 if bad else 0)
