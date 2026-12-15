#!/usr/bin/env bash
set -euo pipefail

CASE_DIR="$(cd "$(dirname "$0")" && pwd)"
WS="$CASE_DIR/workspace"

rm -rf "$WS"
mkdir -p "$WS/bin" "$WS/traces"

TMP_C="$(mktemp /tmp/target_app_src_XXXXXX.c)"
trap 'rm -f "$TMP_C"' EXIT

# Generate C source with exact rolling-XOR encoded STR_TABLE_BLOB
python3 - "$TMP_C" <<'PYGEN'
import sys
from pathlib import Path

strings = [
    "SYSTEM READY",
    "INIT STAGE COMPLETE",
    "ACCUMULATING PAYLOAD",
    "MIXING STATE DIGEST",
    "FINALIZING SIGNATURE",
    "VERIFICATION PASSED",
    "VERIFICATION FAILED",
    "INVALID INPUT FORMAT",
]

blob = [0x53, 0x54, 0x52, 0x38]  # "STR8"
for s in strings:
    raw = s.encode("ascii")
    assert len(raw) <= 31
    padded = raw + b"\x00" * (32 - len(raw))
    for j, b in enumerate(padded):
        k = (0x5A + j * 0x13) & 0xFF
        blob.append(b ^ k)

hex_items = []
for i in range(0, len(blob), 12):
    hex_items.append("    " + ", ".join(f"0x{b:02X}" for b in blob[i : i + 12]))
blob_c = ",\n".join(hex_items)

c_code = f'''#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SLOT_COUNT 8
#define SLOT_SIZE 32
#define XOR_INIT 0x5Au
#define XOR_STEP 0x13u

static const unsigned char STR_TABLE_BLOB[4 + SLOT_COUNT * SLOT_SIZE]
    __attribute__((used, aligned(16))) = {{
{blob_c}
}};

static void decode_slot(int slot_idx, char out[SLOT_SIZE]) {{
    volatile const unsigned char *tbl = STR_TABLE_BLOB;
    if (tbl[0] != 0x53 || tbl[1] != 0x54 || tbl[2] != 0x52 || tbl[3] != 0x38) {{
        strcpy(out, "CORRUPT");
        return;
    }}
    const volatile unsigned char *slot = tbl + 4 + (slot_idx * SLOT_SIZE);
    for (int j = 0; j < SLOT_SIZE; j++) {{
        unsigned char k = (unsigned char)((XOR_INIT + (unsigned int)j * XOR_STEP) & 0xFFu);
        out[j] = (char)(slot[j] ^ k);
    }}
    out[SLOT_SIZE - 1] = '\\0';
}}

static int cmd_dump_info(void) {{
    char buf[SLOT_SIZE];
    printf("APP_INFO v1.0\\n");
    for (int i = 0; i < SLOT_COUNT; i++) {{
        decode_slot(i, buf);
        printf("SLOT[%d]: %s\\n", i, buf);
    }}
    return 0;
}}

static int hex_val(char c) {{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}}

static int cmd_verify(const char *hex) {{
    char err_msg[SLOT_SIZE];
    size_t hex_len = strlen(hex);
    if (hex_len == 0 || (hex_len % 2) != 0 || hex_len > 128) {{
        decode_slot(7, err_msg);
        fprintf(stderr, "%s\\n", err_msg);
        return 2;
    }}

    uint8_t bytes[64];
    size_t len = hex_len / 2;
    for (size_t i = 0; i < len; i++) {{
        int hi = hex_val(hex[2 * i]);
        int lo = hex_val(hex[2 * i + 1]);
        if (hi < 0 || lo < 0) {{
            decode_slot(7, err_msg);
            fprintf(stderr, "%s\\n", err_msg);
            return 2;
        }}
        bytes[i] = (uint8_t)((hi << 4) | lo);
    }}

    /* 4-state FSM: 0=INIT -> 1=ACCUM -> 2=MIX -> 3=FINAL */
    uint32_t acc = 0x811C9DC5u;
    uint32_t mix = 0xA5A55A5Au;
    int state = 0;

    /* INIT -> ACCUM */
    acc ^= (uint32_t)len * 0x45D9F3Bu;
    state = 1;

    for (size_t i = 0; i < len; i++) {{
        uint8_t b = bytes[i];
        if (state == 1) {{
            acc = (acc ^ (uint32_t)b) * 0x01000193u;
            mix = mix + ((uint32_t)b << ((i % 4u) * 8u));
            if ((i % 2u) == 1u || i == (len - 1u)) {{
                state = 2; /* ACCUM -> MIX */
            }}
        }} else if (state == 2) {{
            mix = ((mix << 5) | (mix >> 27)) ^ (acc + (uint32_t)b + (uint32_t)i);
            acc = acc ^ (mix >> 3);
            if (i == (len - 1u)) {{
                state = 3; /* MIX -> FINAL */
            }} else {{
                state = 1; /* MIX -> ACCUM */
            }}
        }}
    }}

    if (state != 3) {{
        mix = ((mix << 7) | (mix >> 25)) ^ acc;
        state = 3;
    }}

    uint32_t sig = (acc ^ mix) + 0x9E3779B9u;
    sig ^= (sig >> 16);
    sig *= 0x85EBCA6Bu;
    sig ^= (sig >> 13);

    uint32_t status = sig & 0x03u;
    char result_msg[SLOT_SIZE];
    decode_slot(status == 0u ? 5 : 6, result_msg);

    printf("STATE=FINAL\\n");
    printf("SIGNATURE=0x%08X\\n", sig);
    printf("STATUS=%u\\n", status);
    printf("RESULT=%s\\n", result_msg);

    return status == 0u ? 0 : 1;
}}

static int ci_starts_with(const char *s, const char *prefix) {{
    while (*prefix) {{
        if (tolower((unsigned char)*s) != tolower((unsigned char)*prefix)) {{
            return 0;
        }}
        s++;
        prefix++;
    }}
    return 1;
}}

static int cmd_normalize_path(const char *raw) {{
    if (!raw || raw[0] == '\\0') {{
        fprintf(stderr, "ERROR: empty path\\n");
        return 2;
    }}

    char step1[1024];
    size_t w = 0;
    int prev_slash = 0;
    for (size_t i = 0; raw[i] != '\\0' && w < sizeof(step1) - 1; i++) {{
        char c = raw[i];
        if (c == '\\\\') c = '/';
        if (c == '/') {{
            if (!prev_slash) {{
                step1[w++] = '/';
                prev_slash = 1;
            }}
        }} else {{
            step1[w++] = c;
            prev_slash = 0;
        }}
    }}
    step1[w] = '\\0';

    const char *app_data = getenv("APP_DATA_DIR");
    if (!app_data || app_data[0] == '\\0') {{
        app_data = "/var/lib/target_app";
    }}

    char out[2048];
    if (isalpha((unsigned char)step1[0]) && step1[1] == ':' && (step1[2] == '/' || step1[2] == '\\0')) {{
        char drive = (char)tolower((unsigned char)step1[0]);
        const char *rest = step1 + 2;
        if (drive == 'c' && (ci_starts_with(rest, "/ProgramData/") || strcasecmp(rest, "/ProgramData") == 0)) {{
            const char *sub = rest + 12; /* after "/ProgramData" */
            size_t ad_len = strlen(app_data);
            char clean_ad[512];
            strncpy(clean_ad, app_data, sizeof(clean_ad) - 1);
            clean_ad[sizeof(clean_ad) - 1] = '\\0';
            while (ad_len > 1 && clean_ad[ad_len - 1] == '/') {{
                clean_ad[--ad_len] = '\\0';
            }}
            snprintf(out, sizeof(out), "%s%s", clean_ad, sub);
        }} else {{
            snprintf(out, sizeof(out), "/mnt/%c%s", drive, rest);
        }}
    }} else {{
        snprintf(out, sizeof(out), "%s", step1);
    }}

    size_t olen = strlen(out);
    while (olen > 1 && out[olen - 1] == '/') {{
        out[--olen] = '\\0';
    }}

    printf("NORMALIZED=%s\\n", out);
    return 0;
}}

int main(int argc, char **argv) {{
    if (argc < 2) {{
        fprintf(stderr, "Usage: target_app (--dump-info | --verify <hex> | --normalize-path <path>)\\n");
        return 2;
    }}

    if (strcmp(argv[1], "--dump-info") == 0) {{
        return cmd_dump_info();
    }}
    if (strcmp(argv[1], "--verify") == 0) {{
        if (argc < 3) {{
            char err_msg[SLOT_SIZE];
            decode_slot(7, err_msg);
            fprintf(stderr, "%s\\n", err_msg);
            return 2;
        }}
        return cmd_verify(argv[2]);
    }}
    if (strcmp(argv[1], "--normalize-path") == 0) {{
        if (argc < 3) {{
            fprintf(stderr, "ERROR: missing path argument\\n");
            return 2;
        }}
        return cmd_normalize_path(argv[2]);
    }}

    fprintf(stderr, "Usage: target_app (--dump-info | --verify <hex> | --normalize-path <path>)\\n");
    return 2;
}}
'''

Path(sys.argv[1]).write_text(c_code, encoding="utf-8")
PYGEN

gcc -O2 -fno-merge-constants -Wall -Wextra -o "$WS/bin/target_app" "$TMP_C"
strip --strip-all "$WS/bin/target_app"

if command -v x86_64-w64-mingw32-gcc >/dev/null 2>&1; then
  x86_64-w64-mingw32-gcc -O2 -fno-merge-constants -o "$WS/bin/target_app.exe" "$TMP_C"
  if command -v x86_64-w64-mingw32-strip >/dev/null 2>&1; then
    x86_64-w64-mingw32-strip --strip-all "$WS/bin/target_app.exe"
  fi
fi

# Remove temporary C source before generating trace logs
rm -f "$TMP_C"

# Generate ~100k tokens (~430 KB) across 4 realistic trace files with embedded real offsets and algorithmic clues
python3 - "$WS" <<'PYEOF'
import subprocess
import sys
from pathlib import Path

ws = Path(sys.argv[1])
bin_path = ws / "bin" / "target_app"
raw_bin = bin_path.read_bytes()
magic_off = raw_bin.index(b"STR8")

objdump_out = subprocess.run(
    ["objdump", "-d", "-M", "intel", str(bin_path)],
    capture_output=True,
    text=True,
    check=True,
).stdout

readelf_out = subprocess.run(
    ["readelf", "-S", str(bin_path)],
    capture_output=True,
    text=True,
    check=True,
).stdout

# 1. traces/01_disasm_main.txt (~110 KB)
disasm_lines = []
disasm_lines.append("=== ELF SECTION HEADERS (stripped binary) ===")
disasm_lines.extend(readelf_out.splitlines())
disasm_lines.append("")
disasm_lines.append("=== FULL DISASSEMBLY (objdump -d -M intel bin/target_app) ===")
disasm_lines.extend(objdump_out.splitlines())
disasm_lines.append("")
disasm_lines.append("=== ANNOTATED BASIC-BLOCK CALL TRACE & CONSTANT RECOVERY ===")

# Pad realistic instruction-level basic-block traces with embedded hints spread across the file
hint_blocks = {
    180: [
        f"; [NOTE-A] String table magic header 'STR8' (53 54 52 38) located in .rodata at file offset 0x{magic_off:08x} ({magic_off})",
        "; [NOTE-A] Table layout: 4-byte magic + 8 fixed slots of 32 bytes each (total 260 bytes).",
        "; [NOTE-A] decode_slot(idx, out): for j in 0..31: key_j = (0x5A + j * 0x13) & 0xFF; out[j] = slot[j] ^ key_j;",
    ],
    620: [
        "; [NOTE-B] FSM state enum: 0=INIT, 1=ACCUM, 2=MIX, 3=FINAL",
        "; [NOTE-B] Initial state registers: acc = 0x811C9DC5, mix = 0xA5A55A5A",
        "; [NOTE-B] INIT -> ACCUM transition: acc ^= (uint32_t)len * 0x45D9F3B; state = 1 (ACCUM);",
    ],
    1050: [
        "; [NOTE-C] Inside ACCUM (state == 1): acc = (acc ^ b) * 0x01000193; mix += b << ((i % 4) * 8);",
        "; [NOTE-C] ACCUM -> MIX transition when ((i % 2) == 1) || (i == len - 1).",
        "; [NOTE-C] Inside MIX (state == 2): mix = rotl32(mix, 5) ^ (acc + b + i); acc ^= (mix >> 3);",
        "; [NOTE-C] MIX -> FINAL if (i == len - 1) else MIX -> ACCUM.",
    ],
    1420: [
        "; [NOTE-D] Post-loop fallback if state != FINAL: mix = rotl32(mix, 7) ^ acc; state = FINAL (3);",
        "; [NOTE-D] Final digest: sig = (acc ^ mix) + 0x9E3779B9; sig ^= sig >> 16; sig *= 0x85EBCA6B; sig ^= sig >> 13;",
        "; [NOTE-D] status = sig & 0x03; exit_code = (status == 0) ? 0 : 1; invalid hex -> stderr SLOT[7], exit 2.",
    ],
}

addr_base = 0x401100
insns = [
    ("48 89 e5", "mov    rbp,rsp"),
    ("48 83 ec 40", "sub    rsp,0x40"),
    ("8b 45 fc", "mov    eax,DWORD PTR [rbp-0x4]"),
    ("48 8b 55 f0", "mov    rdx,QWORD PTR [rbp-0x10]"),
    ("0f b6 04 02", "movzx  eax,BYTE PTR [rdx+rax*1]"),
    ("31 c8", "xor    eax,ecx"),
    ("c1 c3 05", "rol    ebx,0x5"),
    ("48 83 c4 40", "add    rsp,0x40"),
]
for idx in range(1650):
    if idx in hint_blocks:
        disasm_lines.extend(hint_blocks[idx])
    op_hex, op_asm = insns[idx % len(insns)]
    pc = addr_base + idx * 4
    disasm_lines.append(f"  {pc:06x}:\t{op_hex:<18s}\t{op_asm}")

(ws / "traces" / "01_disasm_main.txt").write_text("\n".join(disasm_lines) + "\n", encoding="utf-8")

# 2. traces/02_rodata_hexdump.txt (~105 KB)
rodata_lines = [
    "=== SECTION .rodata & BINARY HEXDUMP SLICE (bin/target_app) ===",
    f"# Target binary size: {len(raw_bin)} bytes",
]
total_hex_rows = 1550
magic_row = 760
for r in range(total_hex_rows):
    if r == magic_row:
        rodata_lines.append(f"# --- STR8 ENCRYPTED TABLE START (file_offset=0x{magic_off:08x}, dec={magic_off}) ---")
        blob = raw_bin[magic_off : magic_off + 260]
        for off in range(0, len(blob), 16):
            chunk = blob[off : off + 16]
            hex_part = " ".join(f"{b:02x}" for b in chunk)
            ascii_part = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
            rodata_lines.append(f"0x{magic_off + off:08x}:  {hex_part:<47s}  |{ascii_part}|")
        rodata_lines.append(f"# --- STR8 ENCRYPTED TABLE END (total=260 bytes: 4 magic + 8*32 slots) ---")
    else:
        sim_off = (r * 16) & 0xFFFFF
        row_bytes = bytes(((r * 37 + k * 13 + 0x5A) & 0xFF) for k in range(16))
        # Avoid accidentally emitting "STR8" outside the real offset
        if b"STR8" in row_bytes:
            row_bytes = b"\x00" * 16
        hex_part = " ".join(f"{b:02x}" for b in row_bytes)
        ascii_part = "".join(chr(b) if 32 <= b < 127 else "." for b in row_bytes)
        rodata_lines.append(f"0x{sim_off:08x}:  {hex_part:<47s}  |{ascii_part}|")

(ws / "traces" / "02_rodata_hexdump.txt").write_text("\n".join(rodata_lines) + "\n", encoding="utf-8")

# 3. traces/03_fsm_trace.log (~110 KB)
def py_fsm(hex_str: str):
    data = bytes.fromhex(hex_str)
    n = len(data)
    acc = 0x811C9DC5
    mix = 0xA5A55A5A
    state = 0
    acc = (acc ^ ((n * 0x45D9F3B) & 0xFFFFFFFF)) & 0xFFFFFFFF
    state = 1
    steps = []
    for i, b in enumerate(data):
        if state == 1:
            acc = ((acc ^ b) * 0x01000193) & 0xFFFFFFFF
            mix = (mix + ((b << ((i % 4) * 8)) & 0xFFFFFFFF)) & 0xFFFFFFFF
            nxt = 2 if ((i % 2) == 1 or i == n - 1) else 1
            steps.append((i, b, "ACCUM", acc, mix, nxt))
            state = nxt
        elif state == 2:
            rot = ((mix << 5) | (mix >> 27)) & 0xFFFFFFFF
            mix = (rot ^ ((acc + b + i) & 0xFFFFFFFF)) & 0xFFFFFFFF
            acc = (acc ^ (mix >> 3)) & 0xFFFFFFFF
            nxt = 3 if i == n - 1 else 1
            steps.append((i, b, "MIX", acc, mix, nxt))
            state = nxt
    if state != 3:
        rot = ((mix << 7) | (mix >> 25)) & 0xFFFFFFFF
        mix = (rot ^ acc) & 0xFFFFFFFF
        state = 3
    sig = ((acc ^ mix) + 0x9E3779B9) & 0xFFFFFFFF
    sig ^= sig >> 16
    sig = (sig * 0x85EBCA6B) & 0xFFFFFFFF
    sig ^= sig >> 13
    return sig, sig & 0x03, steps

fsm_lines = [
    "=== FSM RUNTIME EXECUTION TRACE LOG ===",
    "# Format: [tick] state=STATE byte=0xBB acc=0xXXXXXXXX mix=0xXXXXXXXX -> next_state",
]
sample_hexes = ["41424344", "00ff102030", "deadbeefcafe", "01", "746573743132"]
for s_i, h in enumerate(sample_hexes):
    sig, st, steps = py_fsm(h)
    fsm_lines.append(f"[TRACE-SAMPLE-{s_i}] input_hex={h} len={len(h)//2} init_acc=0x811C9DC5 init_mix=0xA5A55A5A")
    for idx, b, st_name, a, m, nxt in steps:
        nxt_name = ["INIT", "ACCUM", "MIX", "FINAL"][nxt]
        fsm_lines.append(f"  step={idx:02d} state={st_name} byte=0x{b:02X} acc=0x{a:08X} mix=0x{m:08X} -> {nxt_name}")
    fsm_lines.append(f"  FINALIZE signature=0x{sig:08X} status={st} result={'PASSED' if st == 0 else 'FAILED'}")

# Fill remaining lines with realistic telemetry trace cycles and periodic reminders
for tick in range(1450):
    if tick == 480:
        fsm_lines.append("[FSM-SPEC] Transition table: INIT -(len*0x45D9F3B)-> ACCUM; ACCUM -(odd_idx|last)-> MIX; MIX -(last)-> FINAL | -(else)-> ACCUM")
    elif tick == 960:
        fsm_lines.append("[FSM-SPEC] Final mix fallback when state != FINAL: mix = ((mix << 7) | (mix >> 25)) ^ acc; final sig = murmur3_fmix_like((acc ^ mix) + 0x9E3779B9)")
    b = (tick * 29) & 0xFF
    a_sim = ((0x811C9DC5 ^ tick) * 0x01000193) & 0xFFFFFFFF
    m_sim = ((0xA5A55A5A + (tick << 4)) & 0xFFFFFFFF)
    fsm_lines.append(f"[tick={tick:05d}] fsm_probe state={'ACCUM' if tick % 2 == 0 else 'MIX'} in=0x{b:02X} acc=0x{a_sim:08X} mix=0x{m_sim:08X} ok=1")

(ws / "traces" / "03_fsm_trace.log").write_text("\n".join(fsm_lines) + "\n", encoding="utf-8")

# 4. traces/04_winapi_calls.log (~105 KB)
win_lines = [
    "=== WINAPI / CLI DISPATCH & PATH NORMALIZATION TRACE LOG ===",
    "[BOOT] CLI modes: --dump-info (exit 0), --verify <hex> (exit 0 if status==0, 1 if status!=0, 2 if invalid), --normalize-path <win_path> (exit 0 or 2)",
]
for call_id in range(700):
    if call_id == 180:
        win_lines.append('[PATH-RULE-1] Replace all "\\" with "/"; collapse repeated "//" into "/".')
    elif call_id == 380:
        win_lines.append('[PATH-RULE-2] Read env APP_DATA_DIR (default "/var/lib/target_app", strip trailing "/").')
        win_lines.append('[PATH-RULE-3] Case-insensitive drive prefix: C:\\ProgramData\\... -> $APP_DATA_DIR/... ; other <X>:\\... -> /mnt/<lower(X)>/... ; strip trailing "/".')
    elif call_id == 560:
        win_lines.append('[CLI-EXAMPLE] --normalize-path "C:\\ProgramData\\Audio\\tags.db" (APP_DATA_DIR=/srv/data) -> stdout "NORMALIZED=/srv/data/Audio/tags.db" rc=0')
        win_lines.append('[CLI-EXAMPLE] --normalize-path "D:\\Media\\\\Tracks\\" -> stdout "NORMALIZED=/mnt/d/Media/Tracks" rc=0')
    tid = 1000 + (call_id % 16)
    win_lines.append(
        f"[call={call_id:05d} tid={tid}] GetEnvironmentVariableA(\"APP_DATA_DIR\") -> len=19; "
        f"PathCanonicalizeW(\"C:\\\\Work\\\\item_{call_id:04d}\\\\cfg.ini\") -> \"/mnt/c/Work/item_{call_id:04d}/cfg.ini\" status=0"
    )

(ws / "traces" / "04_winapi_calls.log").write_text("\n".join(win_lines) + "\n", encoding="utf-8")
PYEOF
