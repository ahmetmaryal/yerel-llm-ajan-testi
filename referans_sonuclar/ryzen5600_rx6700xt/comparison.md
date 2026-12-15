# Benchmark Karsilastirma Raporu

- **Tarih:** 2026-12-15T07:09:58
- **Harness:** pi-coding-agent (1.9.1)
- **Compaction:** {"enabled": true, "reserveTokens": 16384, "keepRecentTokens": 4096}
- **Tools:** read, bash, edit, write, grep, find, ls, mcp_call, rea

| Model | KV Quant | Context | Sampling | Prompt Eval (t/s) | Decode (t/s) | Pass Rate | Weighted Score | Coding | Daily | General | Out Tokens | Total Tokens | Time (s) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| inkling2mini-gsq-rco-iq3s-64k | q8_0 | 65536 | T=1, top_p=0.95, top_k=20, rep=1 | 254.7 | 39.1 | 1/2 (50.0%) | **95.0** | 95.0 | - | - | 12323.5 | 710652 | 392.77 |
| gemma4-q4kxl-64k | int8 | 65536 | T=1, top_p=0.95, top_k=64, rep=1.1 | 300.0 | 56.0 | 0/2 (0.0%) | **28.5** | 28.5 | - | - | 26713.5 | 630261.5 | 685.04 |
| groot-q4km-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 341.8 | 63.1 | 0/2 (0.0%) | **54.0** | 54.0 | - | - | 51011.5 | 1577966.5 | 1377.19 |
