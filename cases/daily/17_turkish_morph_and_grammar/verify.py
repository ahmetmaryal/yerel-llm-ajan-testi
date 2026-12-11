#!/usr/bin/env python3
import json
import os
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
EXP = os.path.join(CASE_DIR, "expected")


def norm_tr(s: str) -> str:
    return s.strip().replace("’", "'")


def main():
    ans = json.load(open(os.path.join(EXP, "answers.json"), encoding="utf-8"))
    morf_exp = ans["morfoloji"]

    score = 0.0
    notes = []

    # 1. Morfoloji JSONL kontrolu (60 puan: 15 soru x 4 puan)
    morf_out_path = os.path.join(WS, "outputs", "morfoloji_sonuclari.jsonl")
    pred_map = {}
    if os.path.exists(morf_out_path):
        for line in open(morf_out_path, encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict) and "id" in obj:
                    pred_map[str(obj["id"]).strip()] = obj
            except Exception:
                continue

    morf_hits = 0
    morf_misses = []
    for qid, target in morf_exp.items():
        got = pred_map.get(qid)
        if not got:
            morf_misses.append(qid)
            continue
        if qid.startswith("S"):
            if norm_tr(str(got.get("sonuc", ""))) == norm_tr(target["sonuc"]):
                morf_hits += 1
            else:
                morf_misses.append(f"{qid}({got.get('sonuc')})")
        else:
            kok_ok = norm_tr(str(got.get("kok", ""))).lower() == target["kok"]
            yap_ok = bool(got.get("yapim_eki_var_mi")) is target["yapim_eki_var_mi"]
            got_events = sorted({str(x).strip().lower() for x in (got.get("ses_olaylari") or [])})
            exp_events = sorted(target["ses_olaylari"])
            if kok_ok and yap_ok and got_events == exp_events:
                morf_hits += 1
            else:
                morf_misses.append(f"{qid}")

    morf_pts = round((morf_hits / len(morf_exp)) * 60.0, 2)
    score += morf_pts
    notes.append(f"[morfoloji: {morf_pts}/60 ({morf_hits}/{len(morf_exp)})]" + (f" err={morf_misses}" if morf_misses else ""))

    # 2. TDK imla ve anlatim kontrolu (40 puan)
    text_out_path = os.path.join(WS, "outputs", "duzeltilmis_metin.md")
    if not os.path.exists(text_out_path):
        notes.append("[imla: 0/40] outputs/duzeltilmis_metin.md eksik")
    else:
        raw_txt = open(text_out_path, encoding="utf-8", errors="replace").read()
        txt = norm_tr(raw_txt)
        low = " ".join(txt.lower().split())

        req_list = ans["imla_zorunlu"]
        forb_list = ans["imla_yasakli"]

        req_hits = sum(1 for item in req_list if norm_tr(item).lower() in low)
        forb_hits = [item for item in forb_list if norm_tr(item).lower() in low]

        req_pts = (req_hits / len(req_list)) * 25.0
        forb_pts = max(0.0, 15.0 - len(forb_hits) * 3.0)
        keep_list = ans.get("imla_korunacak", [])
        keep_hits = sum(1 for k in keep_list if k in low)
        keep_ratio = keep_hits / len(keep_list) if keep_list else 1.0
        imla_pts = round((req_pts + forb_pts) * min(1.0, keep_ratio / 0.8), 2)
        score += imla_pts
        notes.append(
            f"[imla: {imla_pts}/40] fixes={req_hits}/{len(req_list)} keep={keep_hits}/{len(keep_list)}"
            + (f" remaining_errors={forb_hits}" if forb_hits else "")
        )

    final_score = int(round(score))
    passed = final_score >= 85
    print(json.dumps({
        "score": final_score,
        "passed": passed,
        "details": " | ".join(notes),
    }))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
