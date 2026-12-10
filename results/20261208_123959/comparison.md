# Benchmark Karsilastirma Raporu

- **Tarih:** 2026-12-09T16:58:12
- **Harness:** pi-coding-agent (0.73.1)
- **Compaction:** {"enabled": true, "reserveTokens": 16384, "keepRecentTokens": 4096}
- **Tools:** read, bash, edit, write, grep, find, ls, mcp_call, rea

| Model | KV Quant | Context | Sampling | Prompt Eval (t/s) | Decode (t/s) | Pass Rate | Weighted Score | Coding | Daily | General | Out Tokens | Total Tokens | Time (s) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gemma4-q4kxl-32k | int8 | 32768 | T=1.0, top_p=0.95, top_k=64, rep=1.1 | 4341.3 | 65.8 | 19/39 (48.7%) | **55.19** | 46.55 | 87.5 | 66.5 | 9653.1 | 257898.9 | 272.35 |
