#!/usr/bin/env python3
"""Pareto ile model eleme onerisi.
Kullanim: [HARIC=regex] python scripts/eleme.py [SKOR_TOL=5] [SURE_TOKEN_TOL_YUZDE=15]
Her model ve eleme senaryosu icin EN YENI batchteki skor kullanilir (batchler birlestirilir)."""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runner"))
from run_bench import parse_engine_metadata  # noqa: E402

tol_s = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
tol_p = float(sys.argv[2]) / 100 if len(sys.argv) > 2 else 0.15
haric = re.compile(os.environ["HARIC"]) if os.environ.get("HARIC") else None

screen = {}
for mp in (ROOT / "cases").rglob("meta.json"):
    meta = json.loads(mp.read_text(encoding="utf-8"))
    if "eleme" in meta.get("tags", []):
        screen[meta["id"]] = (meta.get("suite", "coding"), float(meta.get("weight", 1.0)))
if not screen:
    sys.exit("eleme etiketli senaryo yok")

merged = {}
for ap in sorted((ROOT / "results").glob("*/all_models.json")):
    try:
        data = json.loads(ap.read_text(encoding="utf-8"))
    except Exception:
        continue
    for model, entry in data.items():
        if not isinstance(entry, dict) or "error" in entry:
            continue
        if haric and haric.search(model):
            continue
        for c in entry.get("cases", []):
            if c.get("mean_score") is None or c.get("case_id") not in screen:
                continue
            merged.setdefault(model, {})[c["case_id"]] = (ap.parent.name, c)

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
for model, cs in merged.items():
    if not all(k in cs for k in screen):
        continue
    by_suite = {}
    for cid, (suite, w) in screen.items():
        by_suite.setdefault(suite, []).append((float(cs[cid][1]["mean_score"]), w))
    allitems = [x for v in by_suite.values() for x in v]
    rows.append({
        "model": model,
        "overall": wmean(allitems),
        "coding": wmean(by_suite.get("coding", [])),
        "daily": wmean(by_suite.get("daily", [])),
        "general": wmean(by_suite.get("general", [])),
        "elapsed": sum(float(cs[c][1].get("mean_elapsed_s") or 0) for c in screen) / 60.0,
        "outtok": sum(float(cs[c][1].get("mean_output_tokens") or 0) for c in screen) / 1000.0,
        "gb": size_gb(model),
        "n": min(int(cs[c][1].get("num_runs") or 1) for c in screen),
    })


def better(a, b):
    nw, cb = [], []
    for k in ("coding", "daily", "general"):
        nw.append(a[k] >= b[k] - tol_s)
        cb.append(a[k] > b[k] + tol_s)
    for k in ("elapsed", "outtok"):
        nw.append(a[k] <= b[k] * (1 + tol_p))
        cb.append(a[k] < b[k] * (1 - tol_p))
    if a["gb"] and b["gb"]:
        nw.append(a["gb"] <= b["gb"] * 1.05)
        cb.append(a["gb"] < b["gb"] * 0.95)
    return all(nw) and any(cb)


rows.sort(key=lambda r: -r["overall"])
print("%-34s %6s %5s %5s %5s %6s %6s %6s %2s  %s" % ("model", "skor", "cod", "gun", "gen", "dk", "Ktok", "GB", "n", "durum"))
freed = 0.0
for r in rows:
    by = [o["model"] for o in rows if o is not r and better(o, r)]
    if by and r["gb"]:
        freed += r["gb"]
    gb = "-" if r["gb"] is None else "%.1f" % r["gb"]
    durum = ("ELENEBILIR (" + ", ".join(by) + " ustun)") if by else "tut"
    print("%-34s %6.1f %5.1f %5.1f %5.1f %6.1f %6.1f %6s %2d  %s" % (r["model"], r["overall"], r["coding"], r["daily"], r["general"], r["elapsed"], r["outtok"], gb, r["n"], durum))
if rows:
    print("elenebilirlerin model dosyasi: %.1f GB" % freed)
else:
    print("tum eleme senaryolari kapsanan model yok")
print("senaryolar: " + ", ".join(k.split("_")[0] for k in sorted(screen)) + " | tolerans: skor %.0f, sure/token %%%.0f" % (tol_s, tol_p * 100))
print("--- kapsam (kaynak: en yeni batch)")
for m, cs in sorted(merged.items()):
    eksik = [k.split("_")[0] for k in sorted(screen) if k not in cs]
    kaynak = sorted({v[0][4:8] for v in cs.values()})
    print("  %-34s %d/%d  batch:%s  eksik: %s" % (m, len(cs), len(screen), "+".join(kaynak), ",".join(eksik) or "-"))
