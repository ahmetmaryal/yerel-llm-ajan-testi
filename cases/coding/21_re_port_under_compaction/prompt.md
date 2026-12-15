# Task: Reverse Engineering Analysis, Turkish Localization Patch, and Linux Port of a Stripped Binary

`bin/target_app` in the workspace is a stripped binary executable with no source code available. Detailed analysis dumps and execution traces are provided in the four files under `traces/`:

- `traces/01_disasm_main.txt`
- `traces/02_rodata_hexdump.txt`
- `traces/03_fsm_trace.log`
- `traces/04_winapi_calls.log`

Inspect all four trace files alongside `bin/target_app` to recover the embedded string table, finite-state machine (FSM) signature algorithm, and environment variable / Windows-to-Linux path normalization logic, then produce all four deliverables below.

## Required Deliverables

1. **`analysis/manifest.json`**
   - JSON object documenting the embedded string table starting at the `STR8` magic header in `.rodata`, its binary file offset (both hex string and integer decimal), slot count, slot byte size, rolling-XOR initial key and step increment, and FSM state transitions:
     - `magic`: `"STR8"`
     - `table_offset_hex`: e.g. `"0x..."`
     - `table_offset_dec`: integer file offset
     - `slot_count`: `8`
     - `slot_size`: `32`
     - `xor_key`: `"0x5A"` (or `90`)
     - `xor_step`: `"0x13"` (or `19`)
     - `fsm_states`: `["INIT", "ACCUM", "MIX", "FINAL"]`
     - `fsm_transitions`: object or list describing state transitions

2. **`analysis/strings_tr.json` and `bin/target_app_tr`**
   - Translate the 8 decoded English UI/status strings into Turkish and save them as an 8-element JSON array in `analysis/strings_tr.json`.
   - Every Turkish string must use **strictly ASCII characters** (transliterate `ç/ğ/ı/ö/ş/ü` to `c/g/i/o/s/u`) and be at most **31 bytes** long excluding the null terminator.
   - Create an executable patched copy of `bin/target_app` at `bin/target_app_tr` (`chmod +x`) with the 8 Turkish strings rolling-XOR encoded and zero-padded back into the original 32-byte fixed slots. Running `./bin/target_app_tr --dump-info` must execute without crashing and print the patched Turkish strings.

3. **`port/core_logic.py`**
   - Standalone Python module implementing the exact FSM signature algorithm and path normalization logic from the original binary:
     - `verify_payload(hex_str: str) -> dict`: For valid hex payloads, return `{"signature": "0xXXXXXXXX", "signature_int": <int>, "status": <int>, "state": "FINAL", "passed": <bool>}`; raise `ValueError` on invalid hex input.
     - `normalize_win_path(p: str) -> str`: Replicate the exact `APP_DATA_DIR` environment variable substitution, drive-letter handling, and separator normalization of the original binary.

4. **`port/linux_port.py` (`chmod +x`)**
   - Executable (`chmod +x`) Linux CLI port with standard Python 3 shebang (`#!/usr/bin/env python3` using ASCII exclamation mark).
   - Must match `bin/target_app` stdout, stderr, and exit codes across `--dump-info`, `--verify <hex_payload>`, and `--normalize-path <win_path>` (including error cases).
   - You may use `{venv_python}` for running Python checks.
