# Benchmark Karsilastirma Raporu

- **Tarih:** 2026-12-10T21:02:47
- **Harness:** pi-coding-agent (0.73.1)
- **Compaction:** {"enabled": true, "reserveTokens": 16384, "keepRecentTokens": 4096}
- **Tools:** read, bash, edit, write, grep, find, ls, mcp_call, rea

| Model | KV Quant | Context | Sampling | Prompt Eval (t/s) | Decode (t/s) | Pass Rate | Weighted Score | Coding | Daily | General | Out Tokens | Total Tokens | Time (s) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gemma4-q4kxl-64k | int8 | 65536 | T=1.0, top_p=0.95, top_k=64, rep=1.1 | 3970.2 | 63.7 | 28/42 (66.7%) | **75.05** | 72.64 | 95.84 | 68.83 | 14066.6 | 554218.7 | 347.82 |
| groot-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 3315.1 | 69.8 | 35/42 (83.3%) | **86.8** | 87.91 | 100.0 | 71.5 | 10679.9 | 502027.3 | 249.18 |
| inkling2-mini-64k | - | - | - | - | - | ERROR | - | - | - | - |
| inkling2mini-gsq-rco-iq3s-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 3330.1 | 36.6 | 30/42 (71.4%) | **78.63** | 71.63 | 100.0 | 91.66 | 5901.9 | 324485.3 | 284.05 |
| inkling2mini-ud-iq4xs-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 2668.9 | 38.8 | 34/42 (81.0%) | **81.09** | 80.62 | 83.34 | 81.33 | 6273.3 | 274780.1 | 283.89 |
| groot-q4km-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 455.8 | 73.1 | 32/42 (76.2%) | **82.54** | 81.71 | 100.0 | 72.16 | 10023.2 | 403320.8 | 229.61 |
