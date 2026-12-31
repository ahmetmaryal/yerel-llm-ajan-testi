#!/usr/bin/env python3
"""Pareto ile model eleme onerisi. Kullanim: python scripts/eleme.py [SKOR_TOL=5] [SURE_TOKEN_TOL_YUZDE=15]"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runner"))
from run_bench import parse_engine_metadata  # noqa: E402

tol_s = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
tol_p = float(sys.argv[2]) / 100 if len(sys.argv) > 2 else 0.15

screen = {}
for mp in (ROOT / "cases").rglob("meta.json"):
    meta = json.loads(mp.read_text(encoding="utf-8"))
    if "eleme" in meta.get("tags", []):
        screen[meta["id"]] = (meta.get("suite", "coding"), float(meta.get("weight", 1.0)))
if not screen:
    sys.exit("eleme etiketli senaryo yok")

best = {}
cov = {}
for ap in sorted((ROOT / "results").glob("*/all_models.json")):
    try:
        data = json.loads(ap.read_text(encoding="utf-8"))
    except Exception:
        continue
    for model, entry in data.items():
        if not isinstance(entry, dict) or "error" in entry:
            continue
        cases = {c["case_id"]: c for c in entry.get("cases", []) if c.get("mean_score") is not None}
        have = [k for k in screen if k in cases]
        if model not in cov or len(have) >= len(cov[model][1]):
            cov[model] = (ap.parent.name, have)
        if all(k in cases for k in screen):
            best[model] = (ap.parent.name, entry, cases)

try:
    profiles = json.loads((ROOT / "configs/models/profiles.json").read_text(encoding="utf-8"))["profiles"]
except Exception:
    profiles = {}


def size_gb(name):
    try:
        sp = os.path.expanduser(profiles[name]["start_script"])
        return round(Path(parse_engine_metadata(sp)["model_path"]).stat().st_size / 1e9, 1)
    except Exception:
        return None


def wmean(items):
    tw = sum(w for _, w in items)
    return sum(s * w for s, w in items) / tw if tw else 0.0


rows = []
for model, (batch, entry, cases) in best.items():
    by_suite = {}
    for cid, (suite, w) in screen.items():
        by_suite.setdefault(suite, []).append((float(cases[cid]["mean_score"]), w))
    allitems = [x for v in by_suite.values() for x in v]
    rows.append({
        "model": model,
        "overall": wmean(allitems),
        "coding": wmean(by_suite.get("coding", [])),
        "daily": wmean(by_suite.get("daily", [])),
        "general": wmean(by_suite.get("general", [])),
        "elapsed": sum(float(cases[c].get("mean_elapsed_s") or 0) for c in screen) / 60.0,
        "outtok": sum(float(cases[c].get("mean_output_tokens") or 0) for c in screen) / 1000.0,
        "gb": size_gb(model),
    })


def better(a, b):
    nw, cb = [], []
    for k in ("coding", "daily", "general"):
        nw.append(a[k] >= b[k] - tol_s)
        cb.append(a[k] > b[k] + tol_s)
    nw.append(a["elapsed"] <= b["elapsed"] * (1 + tol_p))
    nw.append(a["outtok"] <= b["outtok"] * (1 + tol_p))
    cb.append(a["elapsed"] < b["elapsed"] * (1 - tol_p))
    cb.append(a["outtok"] < b["outtok"] * (1 - tol_p))
    if a["gb"] and b["gb"]:
        nw.append(a["gb"] <= b["gb"] * 1.05)
        cb.append(a["gb"] < b["gb"] * 0.95)
    return all(nw) and any(cb)


rows.sort(key=lambda r: -r["overall"])
print("%-34s %6s %5s %5s %5s %6s %6s %6s  %s" % ("model", "skor", "cod", "gun", "gen", "dk", "Ktok", "GB", "durum"))
freed = 0.0
for r in rows:
    by = [o["model"] for o in rows if o is not r and better(o, r)]
    if by and r["gb"]:
        freed += r["gb"]
    gb = "-" if r["gb"] is None else "%.1f" % r["gb"]
    durum = ("ELENEBILIR (" + ", ".join(by) + " ustun)") if by else "tut"
    print("%-34s %6.1f %5.1f %5.1f %5.1f %6.1f %6.1f %6s  %s" % (r["model"], r["overall"], r["coding"], r["daily"], r["general"], r["elapsed"], r["outtok"], gb, durum))
print("elenebilirlerin model dosyasi: %.1f GB" % freed)
print("senaryolar: " + ", ".join(sorted(screen)) + " | tolerans: skor %.0f, sure/token %%%.0f" % (tol_s, tol_p * 100))
if len(rows) < 2:
    print("karsilastirma icin yeterli model yok; kapsam (batch, eleme senaryosu):")
    for m, (b, have) in sorted(cov.items()):
        eksik = [k.split("_")[0] for k in sorted(screen) if k not in have]
        print("  %-34s %-16s %d/%d eksik: %s" % (m, b, len(have), len(screen), ", ".join(eksik) or "-"))
