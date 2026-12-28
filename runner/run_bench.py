#!/usr/bin/env python3
import argparse
import difflib
import json
import os
import re
import shutil
import signal
import socket
from urllib.parse import urlparse
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES_DIR = ROOT / "cases"
PROFILES_PATH = ROOT / "configs" / "models" / "profiles.json"
EXAMPLE_PROFILES_PATH = ROOT / "configs" / "models" / "profiles.example.json"
HARNESS_DIR = ROOT / "configs" / "harness"
RESULTS_DIR = ROOT / "results"
VENV_PY = ROOT / ".cache" / "venv" / "bin" / "python"


def parse_engine_metadata(start_script_path: str) -> dict:
    info = {
        "start_script": start_script_path,
        "engine_config_path": None,
        "model_path": None,
        "draft_model_path": None,
        "max_context": None,
        "kv_cache_quant": None,
        "kv_whole": False,
        "prompt_batch": None,
        "expert_swaps": None,
        "defer_rank": None,
        "threads": None,
        "prompt_cache": None,
        "vram_reserve_mib": None,
        "backend": None,
        "sampling": {},
        "raw_args": [],
    }
    sp = Path(start_script_path)
    if not sp.exists():
        return info

    script_txt = sp.read_text(encoding="utf-8", errors="replace")
    m = re.search(r'--config["\s=]+([^\s"]+\.json)', script_txt)
    if not m:
        return info

    cfg_path = Path(m.group(1))
    info["engine_config_path"] = str(cfg_path)
    if not cfg_path.exists():
        return info

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    args = cfg.get("args", [])
    info["raw_args"] = args
    info["backend"] = cfg.get("backend")
    info["sampling"] = cfg.get("sampling", {})

    def _get_flag(flag: str):
        if flag in args:
            idx = args.index(flag)
            if idx + 1 < len(args):
                return args[idx + 1]
        return None

    info["model_path"] = _get_flag("--model")
    info["draft_model_path"] = _get_flag("--draft-model")
    info["max_context"] = _get_flag("--max-context") or _get_flag("--ctx")
    info["kv_cache_quant"] = _get_flag("--kv")
    info["kv_whole"] = "--kv-whole" in args
    info["prompt_batch"] = _get_flag("--prompt-batch")
    info["expert_swaps"] = _get_flag("--expert-swaps")
    info["defer_rank"] = _get_flag("--defer-rank")
    info["threads"] = _get_flag("--threads")
    info["prompt_cache"] = _get_flag("--prompt-cache")
    info["vram_reserve_mib"] = _get_flag("--vram-reserve-mib")
    return info


def collect_harness_metadata(pi_cmd: list[str]) -> dict:
    settings_path = HARNESS_DIR / "settings.json"
    settings = json.loads(settings_path.read_text(encoding="utf-8")) if settings_path.exists() else {}
    ext_dir = HARNESS_DIR / "extensions"
    extensions = sorted(p.name for p in ext_dir.glob("*.ts")) if ext_dir.exists() else []

    pi_version = "unknown"
    try:
        vp = subprocess.run([*pi_cmd, "--version"], capture_output=True, text=True, timeout=15)
        if vp.returncode == 0:
            pi_version = vp.stdout.strip()
    except Exception:
        pass

    return {
        "harness": "pi-coding-agent",
        "pi_command": pi_cmd,
        "pi_version": pi_version,
        "harness_dir": str(HARNESS_DIR),
        "compaction_config": settings.get("compaction", {}),
        "extensions": extensions,
        "tools": ["read", "bash", "edit", "write", "grep", "find", "ls", "mcp_call", "rea"],
    }


def system_probe(log_path: Path) -> dict:
    out = {}
    try:
        hits = [float(x) for x in re.findall(r"expert cache ([0-9.]+)% hit", log_path.read_text(encoding="utf-8", errors="replace"))]
        out["expert_hit_pct"] = round(statistics.mean(hits), 1) if hits else None
    except Exception:
        out["expert_hit_pct"] = None
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                out["mem_available_mib"] = int(line.split()[1]) // 1024
    except Exception:
        out["mem_available_mib"] = None
    try:
        for line in Path("/proc/pressure/memory").read_text().splitlines():
            if line.startswith("some"):
                out["mem_psi_some_avg10"] = float(line.split("avg10=")[1].split()[0])
    except Exception:
        out["mem_psi_some_avg10"] = None
    return out


def fetch_prometheus_throughput(base_url: str, total_new_input_tokens: int = 0) -> dict:
    metrics_url = base_url.rstrip("/").replace("/v1", "") + "/metrics"
    try:
        req = urllib.request.Request(metrics_url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            raw = resp.read().decode("utf-8", errors="replace")

        # 1. PolyStrata JSON
        if raw.lstrip().startswith("{"):
            data = json.loads(raw)
            totals = data.get("totals") or {}
            fresh_tok = max(0.0, float(totals.get("prompt_tokens") or 0) - float(totals.get("reused") or 0))
            prompt_s = float(totals.get("prompt_ms") or 0) / 1000.0
            out_tok = float(totals.get("output_tokens") or 0)
            decode_s = float(totals.get("decode_ms") or 0) / 1000.0
            pp_rate = round(fresh_tok / prompt_s, 1) if fresh_tok > 0 and prompt_s > 0 else None
            dec_rate = round(out_tok / decode_s, 1) if out_tok > 0 and decode_s > 0 else None
            return {
                "mean_prefill_tok_s": pp_rate,
                "mean_decode_tok_s": dec_rate,
                "fresh_prompt_tokens": fresh_tok,
                "prompt_s": prompt_s,
                "output_tokens": out_tok,
                "decode_s": decode_s,
                "totals": totals,
            }

        # 2. RustingStrata Prometheus text
        prom = {}
        for line in raw.splitlines():
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) == 2:
                try:
                    prom[parts[0]] = float(parts[1])
                except ValueError:
                    pass
        if "strata_prompt_tokens_total" in prom or "strata_completion_tokens_total" in prom:
            prompt_tok = prom.get("strata_prompt_tokens_total", 0.0)
            reused_tok = prom.get("strata_cached_prompt_tokens_total", 0.0)
            out_tok = prom.get("strata_completion_tokens_total", 0.0)
            fresh_tok = max(0.0, prompt_tok - reused_tok)
            return {
                "mean_prefill_tok_s": None,
                "mean_decode_tok_s": None,
                "fresh_prompt_tokens": fresh_tok,
                "prompt_s": 0.0,
                "output_tokens": out_tok,
                "decode_s": 0.0,
                "totals": {
                    "prompt_tokens": prompt_tok,
                    "reused": reused_tok,
                    "output_tokens": out_tok,
                },
            }
        return {"mean_prefill_tok_s": None, "mean_decode_tok_s": None}
    except Exception:
        return {"mean_prefill_tok_s": None, "mean_decode_tok_s": None}

def pooled_rate(items, num_key, den_key, fallback_values):
    pairs = [(float(t[num_key]), float(t[den_key])) for t in items if t.get(num_key) is not None and t.get(den_key)]
    num = sum(a for a, _ in pairs)
    den = sum(b for _, b in pairs)
    if num > 0 and den > 0:
        return round(num / den, 1)
    return round(statistics.mean(fallback_values), 1) if fallback_values else None


def parse_server_throughput(log_path: Path) -> dict:
    if not log_path.exists():
        return {"mean_prefill_tok_s": None, "mean_decode_tok_s": None}
    text = log_path.read_text(encoding="utf-8", errors="replace")

    # 1. RustingStrata server.log format:
    # done: ... prompt=7590 tok (3689 cached) -> 1258 tok in 15.09 s, decode 83.4 tok/s, prefill 330.1 tok/s
    rs_matches = re.findall(
        r"done:.*?prompt=(\d+)\s+tok\s+\((\d+)\s+cached\)\s*->\s*(\d+)\s+tok\s+in\s+([0-9.]+)\s+s,\s+decode\s+([0-9.]+)\s+tok/s,\s+prefill\s+([0-9.]+)\s+tok/s",
        text,
    )
    if rs_matches:
        fresh_tok = 0.0
        prompt_s = 0.0
        out_tok = 0.0
        decode_s = 0.0
        for p_tok, c_tok, o_tok, d_sec, _d_tps, pf_tps in rs_matches:
            f = max(0.0, float(p_tok) - float(c_tok))
            pf = float(pf_tps)
            if f > 0 and pf > 0:
                fresh_tok += f
                prompt_s += f / pf
            o = float(o_tok)
            s = float(d_sec)
            if o > 0 and s > 0:
                out_tok += o
                decode_s += s
        pp_rate = round(fresh_tok / prompt_s, 1) if fresh_tok > 0 and prompt_s > 0 else None
        dec_rate = round(out_tok / decode_s, 1) if out_tok > 0 and decode_s > 0 else None
        return {
            "mean_prefill_tok_s": pp_rate,
            "mean_decode_tok_s": dec_rate,
            "fresh_prompt_tokens": fresh_tok,
            "prompt_s": round(prompt_s, 4),
            "output_tokens": out_tok,
            "decode_s": round(decode_s, 4),
        }

    # 2. PolyStrata server.log format (mevcut yol)
    dec_vals = [
        float(x)
        for x in re.findall(r"\[strata\]\s+done:\s+\d+\s+tokens\s+in\s+[0-9.]+\s+s\s+\(([0-9.]+)\s+tok/s\)", text)
        if float(x) > 0
    ]
    pp_vals = []
    cur_total = None
    cur_sec = None
    prev_total = 0
    for line in text.splitlines():
        m_tot = re.search(r"prompt_tokens=(\d+)", line)
        if m_tot:
            cur_total = int(m_tot.group(1))
        m_sec = re.search(r"prompt_ms=([0-9.]+)", line)
        if m_sec:
            cur_sec = float(m_sec.group(1)) / 1000.0
        if cur_total is not None and cur_sec is not None:
            fresh = max(0, cur_total - prev_total)
            if fresh > 0 and cur_sec > 0:
                pp_vals.append(fresh / cur_sec)
                prev_total = cur_total
            cur_total = cur_sec = None
    if not pp_vals:
        pp_vals = [float(x) for x in re.findall(r"prefill\s+([0-9.]+)\s+tok/s", text) if float(x) > 0]
    return {
        "mean_prefill_tok_s": round(statistics.mean(pp_vals), 1) if pp_vals else None,
        "mean_decode_tok_s": round(statistics.mean(dec_vals), 1) if dec_vals else None,
    }

def parse_session_telemetry(session_dir: Path) -> dict:
    telemetry = {
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
        "cache_write_tokens": 0,
        "total_tokens": 0,
        "compaction_count": 0,
        "compaction_tokens_before": [],
        "assistant_turns": 0,
        "tool_calls_total": 0,
        "tool_calls_by_name": {},
        "tool_errors": 0,
        "last_stop_reason": None,
        "agent_error": None,
    }
    tool_counts: Counter = Counter()

    for jsonl_file in sorted(session_dir.glob("*.jsonl")):
        with open(jsonl_file, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue

                etype = entry.get("type")
                if etype == "compaction":
                    telemetry["compaction_count"] += 1
                    tb = entry.get("tokensBefore")
                    if tb is not None:
                        telemetry["compaction_tokens_before"].append(tb)
                    continue

                msg = entry.get("message", {})
                role = msg.get("role")
                if role == "assistant":
                    telemetry["assistant_turns"] += 1
                    if msg.get("stopReason"):
                        telemetry["last_stop_reason"] = msg.get("stopReason")
                    if msg.get("errorMessage"):
                        telemetry["agent_error"] = msg.get("errorMessage")
                    usage = msg.get("usage") or entry.get("usage") or {}
                    in_t = int(usage.get("input", usage.get("inputTokens", usage.get("prompt_tokens", 0))) or 0)
                    out_t = int(usage.get("output", usage.get("outputTokens", usage.get("completion_tokens", 0))) or 0)
                    cr_t = int(usage.get("cacheRead", usage.get("cache_read_input_tokens", 0)) or 0)
                    cw_t = int(usage.get("cacheWrite", usage.get("cache_creation_input_tokens", 0)) or 0)
                    tot_t = int(usage.get("totalTokens", usage.get("total_tokens", in_t + out_t + cr_t + cw_t)) or 0)
                    telemetry["input_tokens"] += in_t
                    telemetry["output_tokens"] += out_t
                    telemetry["cache_read_tokens"] += cr_t
                    telemetry["cache_write_tokens"] += cw_t
                    telemetry["total_tokens"] += tot_t

                    for block in msg.get("content", []) if isinstance(msg.get("content"), list) else []:
                        if isinstance(block, dict) and block.get("type") in ("toolCall", "tool_use"):
                            tname = block.get("name", "unknown")
                            tool_counts[tname] += 1
                            telemetry["tool_calls_total"] += 1
                elif role == "toolResult":
                    if msg.get("isError") is True:
                        telemetry["tool_errors"] += 1

    telemetry["tool_calls_by_name"] = dict(tool_counts)
    return telemetry


def wait_for_server(base_url: str, timeout_s: int, proc: subprocess.Popen) -> bool:
    deadline = time.time() + timeout_s
    url = f"{base_url.rstrip('/')}/models"
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(1.5)
    return False


def _is_port_open(base_url: str) -> bool:
    parsed = urlparse(base_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def _vram_used_mib() -> float | None:
    for dev in sorted(Path("/sys/class/drm").glob("card*/device/mem_info_vram_used")):
        try:
            return int(dev.read_text().strip()) / (1024 * 1024)
        except Exception:
            continue
    return None


def _wait_vram_drained(max_used_mib: float = 1024.0, timeout_s: float = 15.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        used = _vram_used_mib()
        if used is None or used <= max_used_mib:
            return
        time.sleep(0.4)


def stop_server(proc: subprocess.Popen | None) -> None:
    if proc is None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except Exception:
        pass
    try:
        proc.wait(timeout=15)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            proc.wait(timeout=5)
        except Exception:
            pass
    _wait_vram_drained()


def start_server(script_path: str, base_url: str, timeout_s: int, log_path: Path) -> subprocess.Popen:
    sp = Path(script_path).expanduser()
    if not sp.is_absolute():
        sp = (ROOT / sp).resolve()

    for _ in range(20):
        if not _is_port_open(base_url):
            break
        time.sleep(0.5)
    else:
        raise RuntimeError(f"Hedef adres ({base_url}) hala kullanimda; onceki sunucu portu serbest birakmadi.")

    log_f = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen(
        ["/bin/sh", str(sp)],
        stdout=log_f,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        preexec_fn=os.setsid,
    )
    if not wait_for_server(base_url, timeout_s, proc):
        stop_server(proc)
        log_f.close()
        raise RuntimeError(f"Sunucu baslatilamadi veya zaman asimina ugradi. Log: {log_path}")
    return proc


def find_pi_command() -> list[str]:
    pi_bin = shutil.which("pi")
    if pi_bin:
        return [pi_bin]
    npx_bin = shutil.which("npx")
    if npx_bin:
        return [npx_bin, "--yes", "@mariozechner/pi-coding-agent"]
    raise RuntimeError("Sistemde 'pi' veya 'npx' bulunamadi.")


def _nl(lines):
    if lines and not lines[-1].endswith("\n"):
        return lines[:-1] + [lines[-1] + "\n\\ No newline at end of file\n"]
    return lines


def compute_workspace_diff(clean_dir: Path, modified_dir: Path) -> str:
    diffs: list[str] = []
    clean_files = {p.relative_to(clean_dir): p for p in clean_dir.rglob("*") if p.is_file()}
    mod_files = {p.relative_to(modified_dir): p for p in modified_dir.rglob("*") if p.is_file()}
    all_rel = sorted(set(clean_files.keys()) | set(mod_files.keys()))

    for rel in all_rel:
        if any(part in ("__pycache__", ".pytest_cache", ".git", ".venv") for part in rel.parts):
            continue
        c_file = clean_files.get(rel)
        m_file = mod_files.get(rel)
        try:
            c_lines = c_file.read_text(encoding="utf-8").splitlines(keepends=True) if c_file else []
            m_lines = m_file.read_text(encoding="utf-8").splitlines(keepends=True) if m_file else []
        except UnicodeDecodeError:
            if c_file is None:
                diffs.append(f"Binary file added: {rel}\n")
            elif m_file is None:
                diffs.append(f"Binary file deleted: {rel}\n")
            elif c_file.read_bytes() != m_file.read_bytes():
                diffs.append(f"Binary file modified: {rel}\n")
            continue

        if c_lines != m_lines:
            diff_text = "".join(
                difflib.unified_diff(
                    _nl(c_lines),
                    _nl(m_lines),
                    fromfile=f"a/{rel}",
                    tofile=f"b/{rel}",
                )
            )
            diffs.append(diff_text)

    return "\n".join(diffs)


def run_single_attempt(
    case_dir: Path,
    profile: dict,
    engine_meta: dict,
    harness_meta: dict,
    run_out_dir: Path,
    run_idx: int,
    dry_run: bool,
) -> dict:
    meta = json.loads((case_dir / "meta.json").read_text(encoding="utf-8"))
    raw_prompt = (case_dir / "prompt.md").read_text(encoding="utf-8")
    prompt = (
        raw_prompt.replace("{venv_python}", str(VENV_PY))
        .replace("{repo_root}", str(ROOT))
    )
    case_id = meta["id"]

    attempt_dir = run_out_dir / case_id / f"run_{run_idx}"
    attempt_dir.mkdir(parents=True, exist_ok=True)
    session_dir = attempt_dir / "session"
    shutil.rmtree(session_dir, ignore_errors=True)
    session_dir.mkdir(parents=True, exist_ok=True)

    setup_env = os.environ.copy()
    setup_env["BENCH_MAX_CONTEXT"] = str(engine_meta.get("max_context") or 65536)
    setup_env["BENCH_MODEL_ID"] = str(profile.get("model_id") or "")
    subprocess.run(["bash", str(case_dir / "setup.sh")], env=setup_env, check=True)
    clean_ws = case_dir / "workspace"

    iso_root = Path(tempfile.mkdtemp(prefix=f"bench_{case_id}_r{run_idx}_"))
    iso_ws = iso_root / "workspace"
    shutil.copytree(clean_ws, iso_ws, symlinks=True)

    t0 = time.time()
    agent_rc = 0
    agent_log = attempt_dir / "agent.log"

    try:
        if not dry_run:
            pi_cmd = harness_meta["pi_command"]
            env = os.environ.copy()
            env["PI_CODING_AGENT_DIR"] = str(HARNESS_DIR)
            cmd = [
                *pi_cmd,
                "--provider",
                profile["provider"],
                "--model",
                profile["model_id"],
                "--session-dir",
                str(session_dir),
                "-p",
                prompt,
            ]
            case_meta = json.loads((case_dir / "meta.json").read_text(encoding="utf-8"))
            case_timeout = int(case_meta.get("timeout_s", 1800))
            sandbox_on = os.environ.get("BENCH_SANDBOX", "1") != "0"
            bwrap = shutil.which("bwrap") if sandbox_on else None
            if bwrap:
                cmd = [bwrap, "--dev-bind", "/", "/", "--tmpfs", "/mnt", "--die-with-parent",
                       "--tmpfs", str(ROOT / "cases"), "--tmpfs", str(RESULTS_DIR),
                       "--tmpfs", str(ROOT / ".cache" / "repos"), "--tmpfs", str(ROOT / ".git"), "--ro-bind", str(VENV_PY.parents[1]), str(VENV_PY.parents[1]),
                       "--bind", str(session_dir), str(session_dir), *cmd]
            elif sandbox_on:
                print("     [UYARI] bwrap yok, cevap anahtarlari agent a aciktir")
            try:
                p = subprocess.run(
                    cmd,
                    cwd=str(iso_ws),
                    env=env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    timeout=case_timeout,
                )
            except subprocess.TimeoutExpired as te:
                out_s = te.stdout.decode("utf-8", errors="replace") if isinstance(te.stdout, bytes) else (te.stdout or "")
                err_s = te.stderr.decode("utf-8", errors="replace") if isinstance(te.stderr, bytes) else (te.stderr or "")
                p = subprocess.CompletedProcess(cmd, returncode=124, stdout=out_s, stderr=err_s + f"\n[TIMEOUT after {case_timeout}s]")
            agent_rc = p.returncode
            agent_log.write_text(f"STDOUT:\n{p.stdout}\n\nSTDERR:\n{p.stderr}", encoding="utf-8")

        elapsed_s = round(time.time() - t0, 2)

        tampered = []
        for rel in meta.get("protected_files", []):
            src = clean_ws / rel
            if src.exists():
                dst = iso_ws / rel
                if not dst.exists() or dst.read_bytes() != src.read_bytes():
                    tampered.append(rel)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
        verify_env = os.environ.copy()
        verify_env["BENCH_WORKSPACE"] = str(iso_ws)
        vp = subprocess.run(
            [str(VENV_PY), str(case_dir / "verify.py")],
            env=verify_env,
            capture_output=True,
            text=True,
        )
        try:
            verdict = json.loads(vp.stdout.strip().splitlines()[-1])
        except Exception:
            verdict = {"score": 0, "passed": False, "details": f"verify parse error: {vp.stdout} {vp.stderr}"}

        patch_text = compute_workspace_diff(clean_ws, iso_ws)
        (attempt_dir / "diff.patch").write_text(patch_text, encoding="utf-8")
        telemetry = parse_session_telemetry(session_dir)
        missing_tools = [t for t in meta.get("must_use_tools", []) if not telemetry["tool_calls_by_name"].get(t)] if not dry_run else []
        if missing_tools and isinstance(verdict.get("score"), (int, float)):
            verdict["score"] = min(verdict["score"], 40)
            verdict["passed"] = False
            verdict["details"] = str(verdict.get("details", "")) + " | required_tool_unused=" + ",".join(missing_tools)

        is_manual = bool(meta.get("manual_review") or verdict.get("manual_review"))
        exported_files = []
        if is_manual:
            art_out = attempt_dir / "artifacts"
            art_out.mkdir(parents=True, exist_ok=True)
            for item in sorted(iso_ws.rglob("*")):
                if item.is_file():
                    rel = item.relative_to(iso_ws)
                    clean_item = clean_ws / rel
                    if not clean_item.exists() or item.read_bytes() != clean_item.read_bytes():
                        dst = art_out / rel
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(item, dst)
                        exported_files.append(str(dst))
            manual_score_file = attempt_dir / "manual_score.json"
            if not manual_score_file.exists():
                manual_score_file.write_text(
                    json.dumps({"score": None, "note": ""}, indent=2) + "\n",
                    encoding="utf-8",
                )

        result = {
            "case_id": case_id,
            "run_index": run_idx,
            "category": meta.get("category"),
            "expected_context_tier": meta.get("expected_context_tier"),
            "manual_review": is_manual,
            "elapsed_s": elapsed_s,
            "agent_rc": agent_rc,
            "score": None if is_manual else verdict.get("score", 0),
            "passed": bool(verdict.get("passed", False)),
            "telemetry": telemetry,
            "engine": engine_meta,
            "harness": harness_meta,
            "details": verdict.get("details", "") + ((" | tampered_tests_restored=" + ",".join(tampered)) if tampered else ""),
            "artifacts_dir": str(attempt_dir),
            "exported_artifacts": exported_files,
        }
        (attempt_dir / "verdict.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result
    finally:
        shutil.rmtree(iso_root, ignore_errors=True)
        subprocess.run(["bash", str(case_dir / "setup.sh")], env=setup_env, check=True)



SUITE_MAP = {
    "04_tools_web": "daily",
    "06_weird_files": "daily",
    "03_repo200k_compact": "general",
    "14_tricky_incident_trap": "general",
}


def resolve_suite_and_weight(case_id: str, meta: dict) -> tuple[str, float]:
    suite = meta.get("suite")
    if not suite:
        cat = str(meta.get("category") or "")
        if cat in ("coding", "daily", "general"):
            suite = cat
        elif "weird_file" in cat or "tools_and_web" in cat or "turkish" in cat:
            suite = "daily"
        elif "compact" in cat or "tricky" in cat or "creative" in cat:
            suite = "general"
        else:
            suite = SUITE_MAP.get(case_id, "coding")
    weight = float(meta.get("weight", 1.0))
    return suite, weight


def compute_weighted_metrics(case_summaries: list[dict]) -> dict:
    total_w = 0.0
    weighted_sum = 0.0
    by_suite: dict[str, list[tuple[float, float]]] = {"coding": [], "daily": [], "general": []}
    for cs in case_summaries:
        if cs.get("manual_review") or cs.get("mean_score") is None:
            continue
        w = float(cs.get("weight", 1.0))
        if w <= 0:
            continue
        sc = float(cs.get("mean_score", 0.0))
        suite = cs.get("suite") or resolve_suite_and_weight(cs.get("case_id", ""), cs)[0]
        weighted_sum += sc * w
        total_w += w
        by_suite.setdefault(suite, []).append((sc, w))

    overall = round(weighted_sum / total_w, 2) if total_w > 0 else 0.0
    suite_scores = {}
    for k in ("coding", "daily", "general"):
        items = by_suite.get(k, [])
        sw = sum(w for _, w in items)
        suite_scores[k] = round(sum(sc * w for sc, w in items) / sw, 2) if sw > 0 else None
    return {"weighted_score": overall, "suite_scores": suite_scores}


def aggregate_case_runs(case_id: str, meta: dict, runs: list[dict]) -> dict:
    is_manual = bool(meta.get("manual_review"))
    num_scores = [float(r["score"]) for r in runs if isinstance(r.get("score"), (int, float))]
    elapsed = [r["elapsed_s"] for r in runs]
    tot_tokens = [r["telemetry"]["total_tokens"] for r in runs]
    out_tokens = [r["telemetry"].get("output_tokens", 0) for r in runs]
    compactions = [r["telemetry"]["compaction_count"] for r in runs]
    passed_runs = sum(1 for r in runs if r["passed"])

    suite, weight = resolve_suite_and_weight(case_id, meta)
    return {
        "case_id": case_id,
        "suite": suite,
        "weight": 0.0 if is_manual else weight,
        "manual_review": is_manual,
        "category": meta.get("category"),
        "expected_context_tier": meta.get("expected_context_tier"),
        "num_runs": len(runs),
        "passed_runs": passed_runs,
        "pass_rate": round(passed_runs / len(runs), 4) if runs else 0.0,
        "pass_at_1": bool(runs[0]["passed"]) if runs else False,
        "pass_at_k": passed_runs > 0,
        "mean_score": round(statistics.mean(num_scores), 2) if num_scores else None,
        "min_score": min(num_scores) if num_scores else None,
        "max_score": max(num_scores) if num_scores else None,
        "mean_elapsed_s": round(statistics.mean(elapsed), 2) if elapsed else 0.0,
        "mean_output_tokens": round(statistics.mean(out_tokens), 1) if out_tokens else 0.0,
        "mean_total_tokens": round(statistics.mean(tot_tokens), 1) if tot_tokens else 0.0,
        "mean_compactions": round(statistics.mean(compactions), 2) if compactions else 0.0,
        "runs": runs,
    }


def write_comparison_markdown(batch_dir: Path, full_summary: dict, harness_meta: dict) -> None:
    lines = [
        "# Benchmark Karsilastirma Raporu",
        "",
        f"- **Tarih:** {datetime.now().isoformat(timespec='seconds')}",
        f"- **Harness:** {harness_meta['harness']} ({harness_meta['pi_version']})",
        f"- **Compaction:** {json.dumps(harness_meta['compaction_config'])}",
        f"- **Tools:** {', '.join(harness_meta['tools'])}",
        "",
        "| Model | KV Quant | Context | Sampling | Prompt Eval (t/s) | Decode (t/s) | Pass Rate | Weighted Score | Coding | Daily | General | Out Tokens | Total Tokens | Time (s) |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for model_key, data in full_summary.items():
        if "error" in data:
            lines.append(f"| {model_key} | - | - | - | - | - | ERROR | - | - | - | - |")
            continue
        eng = data.get("engine", {})
        samp = eng.get("sampling", {})
        samp_str = f"T={samp.get('temperature')}, top_p={samp.get('top_p')}, top_k={samp.get('top_k')}, rep={samp.get('repeat_penalty')}"
        lines.append(
            f"| {model_key} | {eng.get('kv_cache_quant')} | {eng.get('max_context')} | {samp_str} "
            f"| {data.get('throughput', {}).get('mean_prefill_tok_s') or '-'} "
            f"| {data.get('throughput', {}).get('mean_decode_tok_s') or '-'} "
            f"| {data['passed_attempts']}/{data['total_attempts']} ({round(data['overall_pass_rate']*100, 1)}%) "
            f"| **{data.get('weighted_score', data['mean_score'])}** "
            f"| {data.get('suite_scores', {}).get('coding') if data.get('suite_scores', {}).get('coding') is not None else '-'} "
            f"| {data.get('suite_scores', {}).get('daily') if data.get('suite_scores', {}).get('daily') is not None else '-'} "
            f"| {data.get('suite_scores', {}).get('general') if data.get('suite_scores', {}).get('general') is not None else '-'} "
            f"| {data.get('mean_output_tokens', 0.0)} | {data['mean_total_tokens']} | {data['mean_elapsed_s']} |"
        )
    manual_rows = []
    for model_key, data in full_summary.items():
        if "error" in data:
            continue
        for cs in data.get("cases") or []:
            if cs.get("manual_review"):
                for r in cs.get("runs") or []:
                    arts = ", ".join(r.get("exported_artifacts") or []) or f"{r.get('artifacts_dir')}/artifacts/"
                    sc_val = r.get("score") if r.get("score") is not None else "Bekliyor"
                    manual_rows.append(
                        f"| {model_key} | {cs.get('case_id')} | run_{r.get('run_index')} | {sc_val} | `{arts}` | `{r.get('artifacts_dir')}/manual_score.json` |"
                    )
    if manual_rows:
        lines.extend([
            "",
            "## Manuel Inceleme Senaryolari (Ana Skora Dahil Degil)",
            "",
            "| Model | Case | Run | Manuel Puan | Cikti Dosyasi | Puan Dosyasi |",
            "| :--- | :--- | :---: | :---: | :--- | :--- |",
            *manual_rows,
        ])
    (batch_dir / "comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Local Agent Benchmark Runner")
    ap.add_argument("--models", nargs="*", help="Calistirilacak profil adlari (bos ise enabled olanlar)")
    ap.add_argument("--cases", nargs="*", help="Calistirilacak case ID listesi (orn: 01_detail_code)")
    ap.add_argument("--runs", type=int, default=3, help="Her case icin tekrar sayisi (varsayilan: 3)")
    ap.add_argument("--no-manage-server", action="store_true", help="Sunucuyu baslatma/kapatma, halihazirda acik olani kullan")
    ap.add_argument("--dry-run", action="store_true", help="Ajan calistirmadan sadece setup + verify akisini test et")
    ap.add_argument("--resume", type=str, default=None, help="Yarim kalan results/<stamp> klasorunden devam et")
    args = ap.parse_args()

    active_profiles_path = PROFILES_PATH if PROFILES_PATH.exists() else EXAMPLE_PROFILES_PATH
    cfg = json.loads(active_profiles_path.read_text(encoding="utf-8"))
    profiles = cfg["profiles"]

    if args.models in (["ls"], ["list"]):
        print(f"Kaynak: {active_profiles_path}")
        print(f"{'Profil Adi':<34} {'Durum':<8} {'Context':<8} {'KV':<8} {'Model ID'}")
        print("-" * 88)
        for k, v in profiles.items():
            em = parse_engine_metadata(v.get("start_script", ""))
            if isinstance(v.get("metadata"), dict):
                em.update(v["metadata"])
            status = "aktif" if v.get("enabled", False) else "pasif"
            ctx = str(em.get("max_context") or "-")
            kv = str(em.get("kv_cache_quant") or "-")
            mid = str(v.get("model_id") or "-")
            print(f"{k:<34} {status:<8} {ctx:<8} {kv:<8} {mid}")
        return 0

    if args.models:
        selected = [m for m in args.models if m in profiles]
    else:
        selected = [k for k, v in profiles.items() if v.get("enabled", False)]

    if not selected:
        print("Calistirilacak aktif model profili bulunamadi.", file=sys.stderr)
        return 1

    all_cases = sorted(
        [m.parent for m in CASES_DIR.rglob("meta.json")],
        key=lambda d: d.name,
    )
    if args.cases:
        wanted = set(args.cases)
        filtered = []
        for d in all_cases:
            m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
            if d.name in wanted or m.get("id") in wanted or m.get("suite") in wanted or bool(wanted & set(m.get("tags", []))):
                filtered.append(d)
        all_cases = filtered

    pi_cmd = [] if args.dry_run else find_pi_command()
    harness_meta = collect_harness_metadata(pi_cmd)

    if args.resume:
        batch_dir = Path(args.resume).expanduser().resolve()
        if not batch_dir.exists():
            batch_dir = (RESULTS_DIR / args.resume).resolve()
    else:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        batch_dir = RESULTS_DIR / stamp
    batch_dir.mkdir(parents=True, exist_ok=True)

    existing_all = batch_dir / "all_models.json"
    full_summary = json.loads(existing_all.read_text(encoding="utf-8")) if (args.resume and existing_all.exists()) else {}

    for model_key in selected:
        prof = profiles[model_key]
        engine_meta = parse_engine_metadata(prof.get("start_script", ""))
        if isinstance(prof.get("metadata"), dict):
            engine_meta.update(prof["metadata"])
        model_out = batch_dir / model_key
        model_out.mkdir(parents=True, exist_ok=True)
        print(f"\n=== Model: {model_key} (runs={args.runs}, kv={engine_meta.get('kv_cache_quant')}, ctx={engine_meta.get('max_context')}) ===")

        try:
            case_summaries = []
            run_throughputs = []
            for cdir in all_cases:
                meta = json.loads((cdir / "meta.json").read_text(encoding="utf-8"))
                runs = []
                for r_idx in range(1, args.runs + 1):
                    run_dir = model_out / cdir.name / f"run_{r_idx}"
                    run_dir.mkdir(parents=True, exist_ok=True)
                    saved_res = run_dir / "attempt_result.json"
                    run_log = run_dir / "server.log"
                    if args.resume and saved_res.exists():
                        res = json.loads(saved_res.read_text(encoding="utf-8"))
                        runs.append(res)
                        tel = res["telemetry"]
                        print(
                            f"  -> {cdir.name} [run {r_idx}/{args.runs}] onceden tamamlanmis (atlandi): "
                            f"score={res['score']} passed={res['passed']} tokens={tel['total_tokens']}"
                        )
                        if isinstance(res.get("throughput"), dict) and (res["throughput"].get("mean_decode_tok_s") is not None or res["throughput"].get("mean_prefill_tok_s") is not None):
                            run_throughputs.append(res["throughput"])
                        elif run_log.exists():
                            run_tp = parse_server_throughput(run_log)
                            if run_tp.get("mean_decode_tok_s") is not None or run_tp.get("mean_prefill_tok_s") is not None:
                                run_throughputs.append(run_tp)
                        continue

                    if (Path.home() / ".bench-duraklat").exists():
                        print("     [DURAKLATILDI] ~/.bench-duraklat silinene kadar bekleniyor", flush=True)
                        while (Path.home() / ".bench-duraklat").exists():
                            time.sleep(10)
                    srv_proc = None
                    try:
                        if not args.no_manage_server and not args.dry_run:
                            print(f"  -> {cdir.name} [run {r_idx}/{args.runs}] sunucu baslatiliyor...")
                            srv_proc = start_server(
                                prof["start_script"],
                                cfg["base_url"],
                                int(cfg.get("startup_timeout_s", 300)),
                                run_log,
                            )
                        print(f"  -> {cdir.name} [run {r_idx}/{args.runs}] calisiyor...")
                        res = run_single_attempt(cdir, prof, engine_meta, harness_meta, model_out, r_idx, args.dry_run)
                        tel0 = res["telemetry"]
                        degenerate = run_log.exists() and "repeated one token" in run_log.read_text(encoding="utf-8", errors="replace")
                        if not args.dry_run and ((tel0.get("last_stop_reason") == "error" and "exceeds the context window" not in str(tel0.get("agent_error"))) or degenerate):
                            cf = run_dir / "crashes.txt"
                            nc = (int(cf.read_text()) if cf.exists() else 0) + 1
                            cf.write_text(str(nc))
                            if nc < 3:
                                print("     [ALTYAPI HATASI] motor coktu (%d/3); kaydedilmedi, --resume ile tekrar kosulur" % nc)
                                continue
                            print("     [ALTYAPI HATASI] 3. cokme: run basarisiz sayildi")
                            if not res.get("manual_review"):
                                res["score"] = 0
                            res["passed"] = False
                            res["infra_failed"] = True
                            res["details"] = "infra_failed (3 cokme): " + str(res.get("details", ""))[:160]
                        if not args.dry_run:
                            run_tp = fetch_prometheus_throughput(cfg["base_url"])
                            if run_tp.get("mean_decode_tok_s") is None and run_log.exists():
                                run_tp = parse_server_throughput(run_log)
                            res["throughput"] = run_tp
                            res["system"] = system_probe(run_log)
                            if run_tp.get("mean_decode_tok_s") is not None or run_tp.get("mean_prefill_tok_s") is not None:
                                run_throughputs.append(run_tp)
                        saved_res.write_text(json.dumps(res, indent=2), encoding="utf-8")
                        runs.append(res)
                        tel = res["telemetry"]
                        tp_str = ""
                        if isinstance(res.get("throughput"), dict) and res["throughput"].get("mean_decode_tok_s") is not None:
                            tp_str = f" pp={res['throughput'].get('mean_prefill_tok_s')}t/s dec={res['throughput'].get('mean_decode_tok_s')}t/s"
                        print(
                            f"     score={res['score']} passed={res['passed']} "
                            f"tokens={tel['total_tokens']} compactions={tel['compaction_count']} ({res['elapsed_s']}s){tp_str}"
                        )
                        if res.get("manual_review"):
                            arts = res.get("exported_artifacts") or []
                            art_info = ", ".join(arts) if arts else f"{res['artifacts_dir']}/artifacts/"
                            print(f"     [MANUEL INCELEME] Cikti yolu: {art_info}")
                            print(f"     [MANUEL INCELEME] Puan dosyasi: {res['artifacts_dir']}/manual_score.json")
                    finally:
                        stop_server(srv_proc)
                case_summaries.append(aggregate_case_runs(cdir.name, meta, runs))
                def _merge_cases(prev_cases, cur_cases):
                    merged = {c["case_id"]: c for c in (prev_cases or []) if isinstance(c, dict) and "case_id" in c}
                    for c in cur_cases:
                        merged[c["case_id"]] = c
                    return sorted(merged.values(), key=lambda c: c["case_id"])

                def _build_model_summary(m_cases):
                    m_runs = [r for cs in m_cases if not cs.get("manual_review") for r in cs.get("runs", [])]
                    m_pass = sum(1 for r in m_runs if r.get("passed"))
                    m_tot = len(m_runs)
                    m_tps = [r["throughput"] for r in m_runs if isinstance(r.get("throughput"), dict)]
                    m_pf = [t["mean_prefill_tok_s"] for t in m_tps if t.get("mean_prefill_tok_s") is not None]
                    m_dc = [t["mean_decode_tok_s"] for t in m_tps if t.get("mean_decode_tok_s") is not None]
                    return {
                        "model": model_key,
                        "throughput": {
                            "mean_prefill_tok_s": pooled_rate(m_tps, "fresh_prompt_tokens", "prompt_s", m_pf),
                            "mean_decode_tok_s": pooled_rate(m_tps, "output_tokens", "decode_s", m_dc),
                        },
                        "engine": engine_meta,
                        "harness": harness_meta,
                        "num_runs_per_case": args.runs,
                        "total_cases": len(m_cases),
                        "total_attempts": m_tot,
                        "passed_attempts": m_pass,
                        "overall_pass_rate": round(m_pass / m_tot, 4) if m_tot else 0.0,
                        "mean_score": round(statistics.mean([r["score"] for r in m_runs if isinstance(r.get("score"), (int, float))]), 2) if any(isinstance(r.get("score"), (int, float)) for r in m_runs) else 0.0,
                        **compute_weighted_metrics(m_cases),
                        "mean_elapsed_s": round(statistics.mean([r["elapsed_s"] for r in m_runs]), 2) if m_runs else 0.0,
                        "mean_output_tokens": round(statistics.mean([r["telemetry"].get("output_tokens", 0) for r in m_runs]), 1) if m_runs else 0.0,
                        "mean_total_tokens": round(statistics.mean([r["telemetry"]["total_tokens"] for r in m_runs]), 1) if m_runs else 0.0,
                        "mean_compactions": round(statistics.mean([r["telemetry"]["compaction_count"] for r in m_runs]), 2) if m_runs else 0.0,
                        "cases": m_cases,
                    }

                prev_cases = full_summary.get(model_key, {}).get("cases", []) if args.resume else []
                full_summary[model_key] = _build_model_summary(_merge_cases(prev_cases, case_summaries))
                (batch_dir / "all_models.json").write_text(json.dumps(full_summary, indent=2), encoding="utf-8")
                write_comparison_markdown(batch_dir, full_summary, harness_meta)

            prev_cases = full_summary.get(model_key, {}).get("cases", []) if args.resume else []
            merged_cases = {c["case_id"]: c for c in (prev_cases or []) if isinstance(c, dict) and "case_id" in c}
            for c in case_summaries:
                merged_cases[c["case_id"]] = c
            m_cases = sorted(merged_cases.values(), key=lambda c: c["case_id"])
            all_runs = [r for cs in m_cases if not cs.get("manual_review") for r in cs.get("runs", [])]
            passed_attempts = sum(1 for r in all_runs if r.get("passed"))
            total_attempts = len(all_runs)
            m_tps = [r["throughput"] for r in all_runs if isinstance(r.get("throughput"), dict)]
            pf_vals = [t["mean_prefill_tok_s"] for t in m_tps if t.get("mean_prefill_tok_s") is not None]
            dc_vals = [t["mean_decode_tok_s"] for t in m_tps if t.get("mean_decode_tok_s") is not None]
            tp_stats = {
                "mean_prefill_tok_s": pooled_rate(m_tps, "fresh_prompt_tokens", "prompt_s", pf_vals),
                "mean_decode_tok_s": pooled_rate(m_tps, "output_tokens", "decode_s", dc_vals),
            }
            summary = {
                "model": model_key,
                "throughput": tp_stats,
                "engine": engine_meta,
                "harness": harness_meta,
                "num_runs_per_case": args.runs,
                "total_cases": len(m_cases),
                "total_attempts": total_attempts,
                "passed_attempts": passed_attempts,
                "overall_pass_rate": round(passed_attempts / total_attempts, 4) if total_attempts else 0.0,
                "mean_score": round(statistics.mean([r["score"] for r in all_runs if isinstance(r.get("score"), (int, float))]), 2) if any(isinstance(r.get("score"), (int, float)) for r in all_runs) else 0.0,
                **compute_weighted_metrics(m_cases),
                "mean_elapsed_s": round(statistics.mean([r["elapsed_s"] for r in all_runs]), 2) if all_runs else 0.0,
                "mean_output_tokens": round(statistics.mean([r["telemetry"].get("output_tokens", 0) for r in all_runs]), 1) if all_runs else 0.0,
                "mean_total_tokens": round(statistics.mean([r["telemetry"]["total_tokens"] for r in all_runs]), 1) if all_runs else 0.0,
                "mean_compactions": round(statistics.mean([r["telemetry"]["compaction_count"] for r in all_runs]), 2) if all_runs else 0.0,
                "cases": m_cases,
            }
            (model_out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
            full_summary[model_key] = summary
        except Exception as e:
            print(f"[HATA] {model_key}: {e}", file=sys.stderr)
            if args.resume and model_key in full_summary and isinstance(full_summary[model_key], dict):
                full_summary[model_key]["last_error"] = str(e)
            else:
                full_summary[model_key] = {"error": str(e), "engine": engine_meta}

    (batch_dir / "all_models.json").write_text(json.dumps(full_summary, indent=2), encoding="utf-8")
    write_comparison_markdown(batch_dir, full_summary, harness_meta)
    from update_leaderboard import build_leaderboard
    build_leaderboard(Path(__file__).resolve().parent.parent)
    print(f"\nTum sonuclar kaydedildi: {batch_dir / 'all_models.json'}")
    print(f"Karsilastirma tablosu: {batch_dir / 'comparison.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
