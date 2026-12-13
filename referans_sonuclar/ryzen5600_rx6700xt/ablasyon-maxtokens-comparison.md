# Benchmark Karsilastirma Raporu

- **Tarih:** 2026-12-13T18:39:24
- **Harness:** pi-coding-agent (1.9.1)
- **Compaction:** {"enabled": true, "reserveTokens": 16384, "keepRecentTokens": 4096}
- **Tools:** read, bash, edit, write, grep, find, ls, mcp_call, rea

| Model | KV Quant | Context | Sampling | Prompt Eval (t/s) | Decode (t/s) | Pass Rate | Weighted Score | Coding | Daily | General | Out Tokens | Total Tokens | Time (s) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gemma4-q4kxl-64k | int8 | 65536 | T=1.0, top_p=0.95, top_k=64, rep=1.1 | 297.1 | 60.2 | 1/4 (25.0%) | **58.38** | 48.5 | - | 90.0 | 28692.2 | 648653.2 | 643.51 |
| groot-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 134.0 | 68.9 | 3/4 (75.0%) | **83.33** | 100.0 | - | 30.0 | 16528 | 446410.2 | 334.91 |
| groot-q4km-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 278.4 | 73.5 | 4/4 (100.0%) | **100.0** | 100.0 | - | 100.0 | 17298 | 329243.2 | 371.92 |

## Manuel Inceleme Senaryolari (Ana Skora Dahil Degil)

| Model | Case | Run | Manuel Puan | Cikti Dosyasi | Puan Dosyasi |
| :--- | :--- | :---: | :---: | :--- | :--- |
| gemma4-q4kxl-64k | 18_voxel_pagoda_3d | run_1 | Bekliyor | `/home/ahmet/ai/local-agent-bench/results/20261213_164632/gemma4-q4kxl-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_164632/gemma4-q4kxl-64k/18_voxel_pagoda_3d/run_1/manual_score.json` |
| groot-64k | 18_voxel_pagoda_3d | run_1 | Bekliyor | `/home/ahmet/ai/local-agent-bench/results/20261213_164632/groot-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_164632/groot-64k/18_voxel_pagoda_3d/run_1/manual_score.json` |
| groot-q4km-64k | 18_voxel_pagoda_3d | run_1 | Bekliyor | `/home/ahmet/ai/local-agent-bench/results/20261213_164632/groot-q4km-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_164632/groot-q4km-64k/18_voxel_pagoda_3d/run_1/manual_score.json` |
