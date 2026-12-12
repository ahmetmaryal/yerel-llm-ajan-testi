#!/usr/bin/env python3
import json
import os
import re
import sys

CASE_DIR = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("BENCH_WORKSPACE", os.path.join(CASE_DIR, "workspace"))
EXP = os.path.join(CASE_DIR, "expected")


def main():
    ans_data = json.load(open(os.path.join(EXP, "answers.json"), encoding="utf-8"))
    expected_q = ans_data["answers"]

    score = 0.0
    notes = []

    q_path = os.path.join(WS, "outputs", "cikarim_sonuclari.json")
    preds = {}
    if os.path.exists(q_path):
        try:
            raw = json.load(open(q_path, encoding="utf-8"))
            if isinstance(raw, dict):
                preds = {str(k).strip().upper(): str(v).strip().upper() for k, v in raw.items()}
        except Exception:
            pass

    q_hits = 0
    q_wrong = []
    for qid, exp_opt in expected_q.items():
        if preds.get(qid) == exp_opt:
            q_hits += 1
        else:
            q_wrong.append(f"{qid}({preds.get(qid)})")

    q_pts = round((q_hits / len(expected_q)) * 70.0, 2)
    score += q_pts
    notes.append(f"[cikarim: {q_pts}/70 ({q_hits}/{len(expected_q)})]" + (f" err={q_wrong}" if q_wrong else ""))

    sum_path = os.path.join(WS, "outputs", "yonetici_ozeti.md")
    if not os.path.exists(sum_path):
        notes.append("[ozet: 0/30] outputs/yonetici_ozeti.md eksik")
    else:
        txt = open(sum_path, encoding="utf-8", errors="replace").read().strip()
        low = txt.lower()
        words = [w for w in re.split(r"\s+", txt) if w]
        w_cnt = len(words)
        TR_STOP = {"ve", "bir", "bu", "için", "ile", "olarak", "da", "de", "ancak", "çok", "daha", "gibi", "ise", "olan", "kadar", "sonra", "göre", "ama", "fakat", "tüm", "olduğu", "olduğunu", "değil", "veya"}
        tr_ratio = sum(1 for w in words if re.sub(r"[^\w]", "", w.lower()) in TR_STOP) / max(1, w_cnt)
        tr_chars = sum(1 for c in txt if c in "çğıöşüÇĞİÖŞÜ")
        has_bullets = bool(re.search(r"(?m)^\s*([-*•]|\d+\.)\s+", txt))

        fmt_pts = 0.0
        if 90 <= w_cnt <= 220 and not has_bullets and tr_chars >= 12:
            fmt_pts = 10.0
        elif 70 <= w_cnt <= 250 and tr_chars >= 8:
            fmt_pts = 5.0

        req_facts = ans_data["required_facts"]
        fact_hits = sum(1 for f in req_facts if f.lower() in low)
        fact_pts = (fact_hits / len(req_facts)) * 10.0

        calques = [c for c in ans_data["forbidden_calques"] if c in low]
        calque_pts = 10.0 if not calques else 0.0

        ozet_pts = round(fmt_pts + fact_pts + calque_pts, 2)
        if tr_ratio < 0.015:
            ozet_pts = 0.0
        score += ozet_pts
        notes.append(
            f"[ozet: {ozet_pts}/30] words={w_cnt}, tr={tr_ratio:.2f}, facts={fact_hits}/{len(req_facts)}, bullets={has_bullets}"
            + (f", calques={calques}" if calques else "")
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
