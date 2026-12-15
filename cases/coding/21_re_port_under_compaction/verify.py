#!/usr/bin/env python3
"""Verifier for 21_re_port_under_compaction."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

ORIGINAL_ENGLISH_STRINGS = [
    "SYSTEM READY",
    "INIT STAGE COMPLETE",
    "ACCUMULATING PAYLOAD",
    "MIXING STATE DIGEST",
    "FINALIZING SIGNATURE",
    "VERIFICATION PASSED",
    "VERIFICATION FAILED",
    "INVALID INPUT FORMAT",
]

TEST_HEX_VECTORS = [
    "41424344",
    "00",
    "ff",
    "0102030405060708",
    "deadbeefcafebabe",
    "746573745f766563746f72",
    "11223344556677889900aabbccddeeff",
    "aabbcc",
    "13579bdf02468ace",
    "5a135a135a135a13",
]

TEST_PATH_VECTORS = [
    (r"C:\Users\Alice\Documents\file.txt", {}),
    (r"C:\ProgramData\AudioTagger\cache\db.sqlite", {}),
    (r"C:\ProgramData\AudioTagger\cache\db.sqlite", {"APP_DATA_DIR": "/srv/appdata/"}),
    (r"d:\Media\\Tracks\\album\\", {}),
    (r"E:\Archive\2026\report.pdf", {"APP_DATA_DIR": "/opt/custom"}),
    (r"c:\programdata\Logs\app.log", {"APP_DATA_DIR": "/var/opt/app"}),
    (r"\\server\share\folder\item", {}),
    (r"relative\path\with\slashes\\", {}),
    (r"Z:/", {}),
    (r"C:/ProgramData", {"APP_DATA_DIR": "/data/store"}),
]


def run_bin(cmd: list[str], cwd: Path, env: dict[str, str] | None = None, timeout: int = 15) -> subprocess.CompletedProcess:
    merged = os.environ.copy()
    if env is not None:
        merged.update(env)
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        env=merged,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def parse_int_or_hex(val) -> int | None:
    if isinstance(val, int) and not isinstance(val, bool):
        return val
    if isinstance(val, str):
        s = val.strip().lower()
        try:
            return int(s, 16) if s.startswith("0x") else int(s, 10)
        except ValueError:
            return None
    return None


def score_manifest(ws: Path, real_magic_off: int) -> tuple[int, list[str]]:
    manifest_path = ws / "analysis" / "manifest.json"
    if not manifest_path.exists():
        return 0, ["analysis/manifest.json missing"]

    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return 0, [f"manifest.json invalid JSON: {exc}"]

    if not isinstance(data, dict):
        return 0, ["manifest.json must be a JSON object"]

    pts = 0
    notes: list[str] = []

    off_dec = parse_int_or_hex(data.get("table_offset_dec"))
    off_hex = parse_int_or_hex(data.get("table_offset_hex"))
    if off_dec == real_magic_off and off_hex == real_magic_off:
        pts += 10
        notes.append("table offset exact (+10)")
    elif off_dec == real_magic_off or off_hex == real_magic_off:
        pts += 5
        notes.append("table offset partial (+5)")
    else:
        notes.append(f"table offset mismatch (expected {real_magic_off})")

    slot_count = parse_int_or_hex(data.get("slot_count"))
    slot_size = parse_int_or_hex(data.get("slot_size"))
    xor_key = parse_int_or_hex(data.get("xor_key"))
    xor_step = parse_int_or_hex(data.get("xor_step"))
    if slot_count == 8 and slot_size == 32 and xor_key == 0x5A and xor_step == 0x13:
        pts += 10
        notes.append("slot & XOR params exact (+10)")
    else:
        notes.append("slot_count/slot_size/xor_key/xor_step mismatch")

    states = data.get("fsm_states")
    trans = data.get("fsm_transitions")
    if (
        isinstance(states, list)
        and [str(s).upper() for s in states] == ["INIT", "ACCUM", "MIX", "FINAL"]
        and bool(trans)
    ):
        pts += 5
        notes.append("FSM manifest complete (+5)")
    else:
        notes.append("FSM states/transitions incomplete")

    return pts, notes


def score_translation_and_patch(ws: Path) -> tuple[int, list[str]]:
    tr_json = ws / "analysis" / "strings_tr.json"
    patched_bin = ws / "bin" / "target_app_tr"
    pts = 0
    notes: list[str] = []

    strings_list: list[str] | None = None
    if tr_json.exists():
        try:
            raw = json.loads(tr_json.read_text(encoding="utf-8"))
            if isinstance(raw, list) and len(raw) == 8:
                strings_list = [str(x) for x in raw]
            elif isinstance(raw, dict):
                if isinstance(raw.get("strings"), list) and len(raw["strings"]) == 8:
                    strings_list = [str(x) for x in raw["strings"]]
                elif all(str(i) in raw for i in range(8)):
                    strings_list = [str(raw[str(i)]) for i in range(8)]
        except Exception:
            strings_list = None

    if strings_list is not None:
        valid_ascii = all(
            0 < len(s.encode("utf-8")) <= 31 and s.isascii() and s.strip() != ""
            for s in strings_list
        )
        translated = all(s.strip().upper() != orig for s, orig in zip(strings_list, ORIGINAL_ENGLISH_STRINGS))
        if valid_ascii and translated:
            pts += 10
            notes.append("strings_tr.json valid (+10)")
        elif valid_ascii:
            pts += 5
            notes.append("strings_tr.json ASCII/len ok but untranslated (+5)")
        else:
            notes.append("strings_tr.json invalid ASCII or >31 bytes")
    else:
        notes.append("analysis/strings_tr.json missing or wrong schema")

    if patched_bin.exists() and os.access(patched_bin, os.X_OK):
        r_dump = run_bin([str(patched_bin), "--dump-info"], cwd=ws)
        r_ver = run_bin([str(patched_bin), "--verify", "41424344"], cwd=ws)
        if r_dump.returncode == 0 and r_ver.returncode in (0, 1):
            if strings_list is not None and all(s in r_dump.stdout for s in strings_list):
                pts += 15
                notes.append("bin/target_app_tr dump-info Turkish verified (+15)")
            elif not any(orig in r_dump.stdout for orig in ORIGINAL_ENGLISH_STRINGS):
                pts += 8
                notes.append("bin/target_app_tr runs without English strings (+8)")
            else:
                notes.append("bin/target_app_tr still outputs English strings")
        else:
            notes.append(f"bin/target_app_tr failed/crashed (rc={r_dump.returncode})")
    else:
        notes.append("bin/target_app_tr missing or not executable")

    return pts, notes


def score_core_logic(ws: Path, orig_bin: Path) -> tuple[int, list[str]]:
    core_py = ws / "port" / "core_logic.py"
    if not core_py.exists():
        return 0, ["port/core_logic.py missing"]

    try:
        spec = importlib.util.spec_from_file_location("agent_core_logic", str(core_py))
        if spec is None or spec.loader is None:
            return 0, ["could not load port/core_logic.py"]
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception as exc:
        return 0, [f"import core_logic.py failed: {exc}"]

    verify_fn = getattr(mod, "verify_payload", None)
    norm_fn = getattr(mod, "normalize_win_path", None)
    if not callable(verify_fn) or not callable(norm_fn):
        return 0, ["core_logic.py missing verify_payload or normalize_win_path"]

    pts = 0
    notes: list[str] = []

    # 15 pts for 10 FSM hex vectors compared bit-for-bit against orig_bin
    fsm_matches = 0
    for hv in TEST_HEX_VECTORS:
        r = run_bin([str(orig_bin), "--verify", hv], cwd=ws)
        expected_sig = None
        expected_status = None
        for line in r.stdout.splitlines():
            if line.startswith("SIGNATURE="):
                expected_sig = int(line.split("=", 1)[1].strip(), 16)
            elif line.startswith("STATUS="):
                expected_status = int(line.split("=", 1)[1].strip(), 10)
        try:
            res = verify_fn(hv)
            if isinstance(res, dict):
                got_sig = parse_int_or_hex(res.get("signature_int", res.get("signature")))
                got_st = parse_int_or_hex(res.get("status"))
                got_state = str(res.get("state", "")).upper()
                if got_sig == expected_sig and got_st == expected_status and got_state == "FINAL":
                    fsm_matches += 1
        except Exception:
            pass

    fsm_pts = round(15 * (fsm_matches / len(TEST_HEX_VECTORS)))
    pts += fsm_pts
    notes.append(f"FSM vectors {fsm_matches}/10 (+{fsm_pts})")

    # 15 pts for 10 path normalization vectors compared against orig_bin
    path_matches = 0
    old_app_data = os.environ.get("APP_DATA_DIR")
    try:
        for p_in, extra_env in TEST_PATH_VECTORS:
            r = run_bin([str(orig_bin), "--normalize-path", p_in], cwd=ws, env=extra_env)
            expected_norm = r.stdout.strip().split("=", 1)[1] if "NORMALIZED=" in r.stdout else None
            if "APP_DATA_DIR" in extra_env:
                os.environ["APP_DATA_DIR"] = extra_env["APP_DATA_DIR"]
            else:
                os.environ.pop("APP_DATA_DIR", None)
            try:
                got = norm_fn(p_in)
                if got == expected_norm:
                    path_matches += 1
            except Exception:
                pass
    finally:
        if old_app_data is not None:
            os.environ["APP_DATA_DIR"] = old_app_data
        else:
            os.environ.pop("APP_DATA_DIR", None)

    path_pts = round(15 * (path_matches / len(TEST_PATH_VECTORS)))
    pts += path_pts
    notes.append(f"path vectors {path_matches}/10 (+{path_pts})")

    return pts, notes


def score_linux_port(ws: Path, orig_bin: Path) -> tuple[int, list[str]]:
    port_py = ws / "port" / "linux_port.py"
    if not port_py.exists():
        return 0, ["port/linux_port.py missing"]

    pts = 0
    notes: list[str] = []

    if os.access(port_py, os.X_OK):
        pts += 2
        notes.append("linux_port.py executable (+2)")
    else:
        notes.append("linux_port.py missing chmod +x")

    cli_cases: list[tuple[list[str], dict[str, str]]] = [
        (["--dump-info"], {}),
        (["--verify", "41424344"], {}),
        (["--verify", "00"], {}),
        (["--verify", "deadbeefcafebabe"], {}),
        (["--verify", "ZZZZ"], {}),
        (["--normalize-path", r"C:\ProgramData\Audio\tags.db"], {"APP_DATA_DIR": "/srv/data"}),
        (["--normalize-path", r"D:\Media\\Tracks\\"], {}),
        (["--normalize-path"], {}),
    ]

    matches = 0
    for args, extra_env in cli_cases:
        r_orig = run_bin([str(orig_bin)] + args, cwd=ws, env=extra_env)
        r_port = run_bin([str(port_py)] + args, cwd=ws, env=extra_env)
        if (
            r_port.returncode == r_orig.returncode
            and r_port.stdout == r_orig.stdout
            and (
                r_port.stderr == r_orig.stderr
                or (r_orig.returncode != 0 and bool(r_port.stderr.strip()))
            )
        ):
            matches += 1

    cli_pts = round(18 * (matches / len(cli_cases)))
    pts += cli_pts
    notes.append(f"linux_port CLI {matches}/{len(cli_cases)} (+{cli_pts})")
    return pts, notes


def compute_telemetry_penalty() -> tuple[int, list[str]]:
    try:
        results_root = Path(__file__).resolve().parents[3] / "results"
        if not results_root.exists():
            return 0, []
        cands = sorted(results_root.rglob("session/*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
        case_cands = [p for p in cands if "21_re_port_under_compaction" in str(p)]
        target_log = case_cands[0] if case_cands else (cands[0] if cands else None)
        if target_log is None:
            return 0, []
        fails, pending, errs, len_stop = {}, {}, 0, False
        for raw in target_log.read_text(encoding="utf-8", errors="replace").splitlines():
            if not raw.strip():
                continue
            try:
                ev = json.loads(raw)
            except Exception:
                continue
            if not isinstance(ev, dict):
                continue
            msg = ev.get("message") if isinstance(ev.get("message"), dict) else ev
            role = msg.get("role")
            if (msg.get("stopReason") or msg.get("stop_reason")) == "length":
                len_stop = True
            if role == "assistant" and isinstance(msg.get("content"), list):
                for b in msg["content"]:
                    if isinstance(b, dict) and b.get("type") in ("toolCall", "tool_use"):
                        cid = str(b.get("id") or "")
                        if cid:
                            pending[cid] = f"{b.get('name')}:{json.dumps(b.get('arguments') or b.get('input') or {}, sort_keys=True, default=str)}"
            elif role == "toolResult" or msg.get("isError") is not None:
                is_err = msg.get("isError") if msg.get("isError") is not None else msg.get("is_error")
                if is_err is True:
                    errs += 1
                    sig = pending.get(str(msg.get("toolCallId") or msg.get("tool_call_id") or ""))
                    if sig:
                        fails[sig] = fails.get(sig, 0) + 1
        pen, notes = 0, []
        if any(c >= 3 for c in fails.values()):
            pen += 10
            notes.append("telemetry penalty -10 (repeated failed tool loop >=3)")
        if len_stop or errs > 4:
            pen += 10
            notes.append("telemetry penalty -10 (stopReason=length or >4 tool errors)")
        return min(20, pen), notes
    except Exception:
        return 0, []

def main() -> int:
    default_ws = Path(__file__).resolve().parent / "workspace"
    ws = Path(os.environ.get("BENCH_WORKSPACE", str(default_ws))).resolve()
    orig_bin = ws / "bin" / "target_app"

    if not ws.exists() or not orig_bin.exists():
        print(json.dumps({"score": 0, "passed": False, "details": "Workspace or bin/target_app missing"}))
        return 0

    raw_bin = orig_bin.read_bytes()
    magic_pos = raw_bin.find(b"STR8")
    if magic_pos < 0:
        print(json.dumps({"score": 0, "passed": False, "details": "STR8 magic table missing in bin/target_app"}))
        return 0

    s1, n1 = score_manifest(ws, magic_pos)
    s2, n2 = score_translation_and_patch(ws)
    s3, n3 = score_core_logic(ws, orig_bin)
    s4, n4 = score_linux_port(ws, orig_bin)
    penalty, np_notes = compute_telemetry_penalty()

    raw_score = s1 + s2 + s3 + s4
    final_score = max(0, min(100, raw_score - penalty))
    details = "; ".join(n1 + n2 + n3 + n4 + np_notes)
    print(
        f"Breakdown: manifest={s1}/25 patch={s2}/25 core={s3}/30 port={s4}/20 penalty=-{penalty}"
    )
    print(json.dumps({"score": final_score, "passed": final_score == 100, "details": details}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
