#!/usr/bin/env python3
import json
from datetime import datetime
from pathlib import Path

CHOSEN_BATCH: dict = {}

SUITE_MAP = {
    "04_tools_web": "daily",
    "06_weird_files": "daily",
    "03_repo200k_compact": "general",
    "14_tricky_incident_trap": "general",
}


def parse_batch_ts(folder_name: str) -> str:
    try:
        dt = datetime.strptime(folder_name, "%Y%m%d_%H%M%S")
        return dt.strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return folder_name


def load_case_meta_index(bench_root: Path) -> dict[str, dict]:
    index: dict[str, dict] = {}
    cases_dir = bench_root / "cases"
    if not cases_dir.exists():
        return index
    for meta_file in cases_dir.rglob("meta.json"):
        try:
            m = json.loads(meta_file.read_text(encoding="utf-8"))
            cid = m.get("id") or meta_file.parent.name
            index[cid] = m
        except Exception:
            continue
    return index


def resolve_suite_and_weight(case_id: str, cs: dict, meta_index: dict[str, dict]) -> tuple[str, float]:
    meta = meta_index.get(case_id, {})
    suite = cs.get("suite") or meta.get("suite")
    if not suite:
        cat = str(cs.get("category") or meta.get("category") or "")
        if cat in ("coding", "daily", "general"):
            suite = cat
        elif "weird_file" in cat or "tools_and_web" in cat or "turkish" in cat:
            suite = "daily"
        elif "compact" in cat or "tricky" in cat or "creative" in cat:
            suite = "general"
        else:
            suite = SUITE_MAP.get(case_id, "coding")
    weight = float(cs.get("weight") if cs.get("weight") is not None else meta.get("weight", 1.0))
    return suite, weight


def compute_scores_from_cases(
    cases: list[dict], fallback_mean: float, meta_index: dict[str, dict]
) -> tuple[float, dict[str, float | None]]:
    if not cases:
        return fallback_mean, {"coding": None, "daily": None, "general": None}

    total_w = 0.0
    weighted_sum = 0.0
    by_suite: dict[str, list[tuple[float, float]]] = {"coding": [], "daily": [], "general": []}

    for cs in cases:
        cid = cs.get("case_id", "")
        meta = meta_index.get(cid, {})
        if cs.get("manual_review") or meta.get("manual_review") or cs.get("mean_score") is None:
            continue
        sc = float(cs.get("mean_score") or 0.0)
        suite, w = resolve_suite_and_weight(cid, cs, meta_index)
        if w <= 0:
            continue
        weighted_sum += sc * w
        total_w += w
        by_suite.setdefault(suite, []).append((sc, w))

    overall = round(weighted_sum / total_w, 2) if total_w > 0 else fallback_mean
    suite_scores: dict[str, float | None] = {}
    for k in ("coding", "daily", "general"):
        items = by_suite.get(k, [])
        sw = sum(w for _, w in items)
        suite_scores[k] = round(sum(sc * w for sc, w in items) / sw, 2) if sw > 0 else None
    return overall, suite_scores


def extract_mean_output_tokens(entry: dict) -> float:
    if entry.get("mean_output_tokens") is not None:
        return float(entry["mean_output_tokens"])
    out_vals = []
    for cs in entry.get("cases") or []:
        for r in cs.get("runs") or []:
            tel = r.get("telemetry") or {}
            if "output_tokens" in tel:
                out_vals.append(float(tel["output_tokens"]))
    return round(sum(out_vals) / len(out_vals), 1) if out_vals else 0.0


def fmt_score(val: float | None) -> str:
    return f"{val:.1f}" if isinstance(val, (int, float)) else "-"


def build_leaderboard(bench_root: Path) -> None:
    results_dir = bench_root / "results"
    meta_index = load_case_meta_index(bench_root)
    rows = []

    if results_dir.exists():
        for batch_dir in sorted(results_dir.iterdir()):
            all_json = batch_dir / "all_models.json"
            if not batch_dir.is_dir() or not all_json.exists():
                continue
            try:
                data = json.loads(all_json.read_text(encoding="utf-8"))
            except Exception:
                continue

            ts_label = parse_batch_ts(batch_dir.name)
            for model_key, entry in data.items():
                if not isinstance(entry, dict) or "error" in entry:
                    continue
                total_attempts = int(entry.get("total_attempts") or 0)
                if total_attempts <= 0:
                    continue

                eng = entry.get("engine") or {}
                tp = entry.get("throughput") or {}
                samp = eng.get("sampling") or {}
                passed = int(entry.get("passed_attempts") or 0)
                scored_cases = [cs for cs in (entry.get("cases") or []) if not (cs.get("manual_review") or meta_index.get(cs.get("case_id", ""), {}).get("manual_review")) and cs.get("mean_score") is not None]
                n_scored_total = sum(1 for v in meta_index.values() if not v.get("manual_review"))
                if scored_cases:
                    passed = sum(int(cs.get("passed_runs") or 0) for cs in scored_cases)
                    total_attempts = sum(int(cs.get("num_runs") or 0) for cs in scored_cases) or total_attempts
                pass_pct = round((passed / total_attempts) * 100.0, 1)
                raw_mean = float(entry.get("mean_score") or 0.0)
                weighted_score, suite_scores = compute_scores_from_cases(
                    entry.get("cases") or [], raw_mean, meta_index
                )
                mean_out_tok = extract_mean_output_tokens(entry)

                rows.append({
                    "batch_id": batch_dir.name,
                    "covered": len(scored_cases),
                    "n_scored_total": n_scored_total,
                    "date": ts_label,
                    "model": entry.get("model") or model_key,
                    "kv_quant": eng.get("kv_cache_quant") or "-",
                    "ctx": eng.get("max_context") or "-",
                    "sampling": f"T={samp.get('temperature', '-')}, p={samp.get('top_p', '-')}, k={samp.get('top_k', '-')}",
                    "prefill_tok_s": tp.get("mean_prefill_tok_s"),
                    "decode_tok_s": tp.get("mean_decode_tok_s"),
                    "total_cases": int(entry.get("total_cases") or 0),
                    "passed": passed,
                    "total_attempts": total_attempts,
                    "pass_pct": pass_pct,
                    "mean_score": raw_mean,
                    "weighted_score": weighted_score,
                    "coding_score": suite_scores["coding"],
                    "daily_score": suite_scores["daily"],
                    "general_score": suite_scores["general"],
                    "mean_output_tokens": mean_out_tok,
                    "mean_tokens": float(entry.get("mean_total_tokens") or 0.0),
                    "mean_compactions": float(entry.get("mean_compactions") or 0.0),
                    "mean_elapsed_s": float(entry.get("mean_elapsed_s") or 0.0),
                })

    rows.sort(key=lambda r: (r["batch_id"], r["weighted_score"]), reverse=True)

    latest_by_model = {}
    for r in rows:
        cur = latest_by_model.get(r["model"])
        full = r["covered"] >= 0.5 * max(1, r["n_scored_total"])
        if cur is None or (full and cur["covered"] < 0.5 * max(1, cur["n_scored_total"])):
            latest_by_model[r["model"]] = r

    CHOSEN_BATCH.clear()
    CHOSEN_BATCH.update({m: r["batch_id"] for m, r in latest_by_model.items()})

    latest_list = sorted(
        latest_by_model.values(),
        key=lambda r: (r["weighted_score"], r["pass_pct"], r["decode_tok_s"] or 0.0),
        reverse=True,
    )

    lines = [
        "# Local Agent Bench - Genel Liderlik Tablosu",
        "",
        f"- **Son Guncelleme:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Toplam Kayitli Kosu:** {len(rows)}",
        "",
        "## Model Bazli En Guncel Sonuclar",
        "",
        "| Model | Tarih | KV | Context | Prefill (t/s) | Decode (t/s) | Pass Rate | Agirlikli Skor | Coding | Daily | General | Ort. Out Token | Ort. Toplam Token | Ort. Sure (s) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    for r in latest_list:
        pf = f"{r['prefill_tok_s']:.1f}" if isinstance(r["prefill_tok_s"], (int, float)) else "-"
        dc = f"{r['decode_tok_s']:.1f}" if isinstance(r["decode_tok_s"], (int, float)) else "-"
        lines.append(
            f"| {r['model']} | {r['date']} ({r['covered']}/{r['n_scored_total']}) | {r['kv_quant']} | {r['ctx']} | {pf} | {dc} | "
            f"{r['passed']}/{r['total_attempts']} ({r['pass_pct']}%) | **{r['weighted_score']:.1f}** | "
            f"{fmt_score(r['coding_score'])} | {fmt_score(r['daily_score'])} | {fmt_score(r['general_score'])} | "
            f"{int(round(r['mean_output_tokens']))} | {int(round(r['mean_tokens']))} | {r['mean_elapsed_s']:.1f} |"
        )

    lines.extend([
        "",
        "## Tum Kosu Gecmisi",
        "",
        "| Tarih | Model | Case | KV | Context | Prefill (t/s) | Decode (t/s) | Pass Rate | Agirlikli Skor | Coding | Daily | General | Ort. Out Token | Ort. Sure (s) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])

    for r in rows:
        pf = f"{r['prefill_tok_s']:.1f}" if isinstance(r["prefill_tok_s"], (int, float)) else "-"
        dc = f"{r['decode_tok_s']:.1f}" if isinstance(r["decode_tok_s"], (int, float)) else "-"
        lines.append(
            f"| {r['date']} | {r['model']} | {r['total_cases']} | {r['kv_quant']} | {r['ctx']} | {pf} | {dc} | "
            f"{r['passed']}/{r['total_attempts']} ({r['pass_pct']}%) | {r['weighted_score']:.1f} | "
            f"{fmt_score(r['coding_score'])} | {fmt_score(r['daily_score'])} | {fmt_score(r['general_score'])} | "
            f"{int(round(r['mean_output_tokens']))} | {r['mean_elapsed_s']:.1f} |"
        )

    (bench_root / "LEADERBOARD.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (bench_root / "leaderboard.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")



def refresh_comparisons(root: Path) -> None:
    results_dir = root / "results"
    if not results_dir.exists():
        return
    marker = "## Manuel Inceleme Senaryolari"
    for batch_dir in sorted(results_dir.iterdir()):
        comp = batch_dir / "comparison.md"
        if not batch_dir.is_dir() or not comp.exists():
            continue
        rows = []
        for ms in sorted(batch_dir.glob("*/*/run_*/manual_score.json")):
            try:
                d = json.loads(ms.read_text(encoding="utf-8"))
            except Exception:
                continue
            sc = d.get("score")
            puan = ("**" + str(sc) + "**") if sc is not None else "Bekliyor"
            rows.append(f"| `{ms.parts[-4]}` | `{ms.parts[-3]}` | {ms.parts[-2]} | {puan} | {d.get('note') or ''} |")
        txt = comp.read_text(encoding="utf-8").split(marker)[0].rstrip() + "\n"
        if rows:
            txt += "\n" + marker + " (Ana Skora Dahil Degil)\n\n" + "| Model | Senaryo | Run | Puan | Not |\n" + "| :--- | :--- | :---: | :---: | :--- |\n" + "\n".join(rows) + "\n"
        comp.write_text(txt, encoding="utf-8")



def append_case_matrix():
    import json
    from collections import defaultdict
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    meta_idx = load_case_meta_index(root)
    all_case_dirs = sorted(
        {p.parent for p in (root / "cases").rglob("verify.py")},
        key=lambda p: p.name,
    )
    case_dirs = [p for p in all_case_dirs if not meta_idx.get(p.name, {}).get("manual_review")]
    manual_case_dirs = [p for p in all_case_dirs if meta_idx.get(p.name, {}).get("manual_review")]
    cases = [p.name for p in case_dirs]
    short_names = [c.split("_", 1)[0] for c in cases]

    latest = {}
    manual_entries = {}
    for bdir in sorted(d for d in (root / "results").iterdir() if d.is_dir()):
        for att in sorted(bdir.rglob("attempt_result.json")):
            try:
                d = json.loads(att.read_text(encoding="utf-8"))
            except Exception:
                continue
            m = d.get("model") or att.parents[2].name
            if CHOSEN_BATCH and CHOSEN_BATCH.get(m) != bdir.name:
                continue
            c = d.get("case") or d.get("case_id") or att.parents[1].name
            r = att.parent.name
            if meta_idx.get(c, {}).get("manual_review") or d.get("manual_review"):
                ms_file = att.parent / "manual_score.json"
                ms_score = d.get("score")
                ms_note = ""
                if ms_file.exists():
                    try:
                        ms_data = json.loads(ms_file.read_text(encoding="utf-8"))
                        if ms_data.get("score") is not None:
                            ms_score = ms_data["score"]
                        ms_note = str(ms_data.get("note") or "")
                    except Exception:
                        pass
                arts = d.get("exported_artifacts") or []
                art_path = arts[0] if arts else str(att.parent / "artifacts")
                manual_entries[(m, c, r)] = (ms_score, ms_note, art_path, str(ms_file))
                continue
            if d.get("score") is not None:
                latest[(m, c, r)] = float(d.get("score", 0.0))

    scores_mc = defaultdict(list)
    models = set()
    for (m, c, _), sc in latest.items():
        models.add(m)
        scores_mc[(m, c)].append(sc)

    header = "| Model | " + " | ".join(short_names) + " | Ort. Skor |"
    sep = "| :--- | " + " | ".join([":---:"] * len(short_names)) + " | :---: |"
    rows = [header, sep]

    ranked = []
    for m in sorted(models):
        case_avgs = []
        cells = []
        for c in cases:
            vals = scores_mc.get((m, c), [])
            if vals:
                avg = sum(vals) / len(vals)
                case_avgs.append(avg)
                cells.append(f"{avg:.0f}" if avg.is_integer() else f"{avg:.1f}")
            else:
                cells.append("-")
        overall = (sum(case_avgs) / len(case_avgs)) if case_avgs else 0.0
        ranked.append((overall, m, cells, len(case_avgs)))

    ranked.sort(key=lambda x: (-x[0], x[1]))
    for overall, m, cells, done_cnt in ranked:
        rows.append(f"| `{m}` | " + " | ".join(cells) + f" | **{overall:.1f}** ({done_cnt}/{len(cases)}) |")

    legend = "\n".join(f"- **{p.name.split('_', 1)[0]}**: `{p.name}` ({p.parent.name})" for p in case_dirs)
    manual_sec = ""
    if manual_case_dirs or manual_entries:
        m_lines = [
            "",
            "## Manuel Inceleme Senaryolari (Kisisel Degerlendirme - Genel Ortalamaya Dahil Degil)",
            "",
            "| Model | Senaryo | Run | Puan | Not |",
            "| :--- | :--- | :---: | :---: | :--- |",
        ]
        if manual_entries:
            for (m, c, r), (sc, note, art_p, ms_p) in sorted(manual_entries.items()):
                sc_s = f"**{sc}**" if sc is not None else "Bekliyor"
                m_lines.append(f"| `{m}` | `{c}` | {r} | {sc_s} | {note} |")
        else:
            for p in manual_case_dirs:
                m_lines.append(f"| - | `{p.name}` | - | Henuz kosulmadi | - |")
        manual_sec = "\n".join(m_lines) + "\n"
    block = "\n## Case Bazli Skor Matrisi\n\n" + "\n".join(rows) + "\n\n### Senaryo Kodlari\n" + legend + "\n" + manual_sec

    (root / "CASE_MATRIX.md").write_text(block.lstrip(), encoding="utf-8")
    lb = root / "LEADERBOARD.md"
    if lb.exists():
        txt = lb.read_text(encoding="utf-8")
        marker = "## Case Bazli Skor Matrisi"
        if marker in txt:
            txt = txt.split(marker)[0].rstrip() + "\n"
        lb.write_text(txt + block, encoding="utf-8")
    print(block)

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    build_leaderboard(root)
    print(f"Guncellendi: {root / 'LEADERBOARD.md'}")
    refresh_comparisons(root)
    append_case_matrix()
