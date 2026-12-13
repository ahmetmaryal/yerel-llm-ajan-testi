#!/usr/bin/env python3
"""Kullanim: python scripts/profil_ekle.py KAYNAK_PROFIL YENI_PROFIL BAGLAM   (ornek: groot-q4km-64k groot-q4km-128k 131072)"""
import copy
import json
import shutil
import sys
from pathlib import Path

if len(sys.argv) != 4:
    sys.exit(__doc__)
src_name, new_name, ctx = sys.argv[1], sys.argv[2], int(sys.argv[3])
ROOT = Path(__file__).resolve().parents[1]
pp = ROOT / "configs/models/profiles.json"
mp = ROOT / "configs/harness/models.json"
prof = json.loads(pp.read_text(encoding="utf-8"))
if src_name not in prof["profiles"]:
    sys.exit("kaynak profil yok: " + src_name)
if new_name in prof["profiles"]:
    sys.exit("yeni profil zaten var: " + new_name)
src = prof["profiles"][src_name]
script = Path(src["start_script"]).expanduser()
text = script.read_text(encoding="utf-8")
toks = text.replace(chr(34), " ").replace("=", " ").split()
cfg = next((toks[i + 1] for i, t in enumerate(toks[:-1]) if t == "--config" and toks[i + 1].endswith(".json")), None)
if not cfg:
    sys.exit("start_script icinde --config yolu bulunamadi")
cfg_path = Path(cfg).expanduser()
conf = json.loads(cfg_path.read_text(encoding="utf-8"))
args = conf.get("args", [])
if "--max-context" not in args:
    sys.exit("config icinde --max-context yok")
args[args.index("--max-context") + 1] = str(ctx)
suffix = "-" + str(ctx // 1024) + "k"
new_cfg = cfg_path.with_name(cfg_path.stem + suffix + cfg_path.suffix)
new_script = script.with_name(script.stem + suffix + script.suffix)
new_cfg.write_text(json.dumps(conf, indent=2, ensure_ascii=False) + chr(10), encoding="utf-8")
new_script.write_text(text.replace(cfg, str(new_cfg)), encoding="utf-8")
new_script.chmod(script.stat().st_mode)
new = copy.deepcopy(src)
new["start_script"] = str(new_script)
new["model_id"] = new_name
new["enabled"] = False
if isinstance(new.get("metadata"), dict) and "max_context" in new["metadata"]:
    new["metadata"]["max_context"] = str(ctx)
shutil.copy(pp, str(pp) + ".bak")
prof["profiles"][new_name] = new
pp.write_text(json.dumps(prof, indent=2, ensure_ascii=False) + chr(10), encoding="utf-8")


def add_model(x):
    if isinstance(x, list):
        out = []
        for i in x:
            out.append(add_model(i))
            if isinstance(i, dict) and i.get("id") == src["model_id"]:
                j = copy.deepcopy(i)
                j["id"] = new_name
                j["name"] = str(i.get("name", new_name)) + " [" + str(ctx // 1024) + "K]"
                j["contextWindow"] = ctx
                out.append(j)
        return out
    if isinstance(x, dict):
        return {k: add_model(v) for k, v in x.items()}
    return x


shutil.copy(mp, str(mp) + ".bak")
mp.write_text(json.dumps(add_model(json.loads(mp.read_text(encoding="utf-8"))), indent=2, ensure_ascii=False) + chr(10), encoding="utf-8")
print("eklendi: " + new_name + " (pasif). Duman testi:")
print("  .cache/venv/bin/python runner/run_bench.py --models " + new_name + " --cases 15_dynamic_ctx_compact --runs 1")
print("Calisirsa profiles.json icinde enabled=true yap.")
