# Benchmark Karsilastirma Raporu

- **Tarih:** 2026-12-10T21:49:57
- **Harness:** pi-coding-agent (0.73.1)
- **Compaction:** {"enabled": true, "reserveTokens": 16384, "keepRecentTokens": 4096}
- **Tools:** read, bash, edit, write, grep, find, ls, mcp_call, rea

| Model | KV Quant | Context | Sampling | Prompt Eval (t/s) | Decode (t/s) | Pass Rate | Weighted Score | Coding | Daily | General | Out Tokens | Total Tokens | Time (s) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gemma4-q4kxl-64k | int8 | 65536 | T=1.0, top_p=0.95, top_k=64, rep=1.1 | 3751.4 | 53.5 | 0/3 (0.0%) | **0.0** | 0.0 | - | - | 22567 | 1123451 | 624.33 |
