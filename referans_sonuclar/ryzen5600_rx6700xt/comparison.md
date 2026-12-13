# Benchmark Karsilastirma Raporu

- **Tarih:** 2026-12-13T16:37:56
- **Harness:** pi-coding-agent (1.9.1)
- **Compaction:** {"enabled": true, "reserveTokens": 16384, "keepRecentTokens": 4096}
- **Tools:** read, bash, edit, write, grep, find, ls, mcp_call, rea

| Model | KV Quant | Context | Sampling | Prompt Eval (t/s) | Decode (t/s) | Pass Rate | Weighted Score | Coding | Daily | General | Out Tokens | Total Tokens | Time (s) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| groot-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 190.8 | 71.7 | 14/18 (77.8%) | **84.7** | 88.37 | 69.75 | 88.75 | 10585.2 | 340004.2 | 234.18 |
| groot-q4km-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 364.2 | 72.6 | 14/18 (77.8%) | **85.28** | 88.37 | 69.5 | 91.25 | 10337.4 | 366007.2 | 220.36 |
| inkling2mini-gsq-rco-iq3s-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 284.1 | 41.0 | 15/18 (83.3%) | **87.66** | 88.37 | 75.0 | 96.25 | 5392.4 | 218013.4 | 201.25 |
| gemma4-q4kxl-64k | int8 | 65536 | T=1.0, top_p=0.95, top_k=64, rep=1.1 | 262.0 | 64.0 | 12/18 (66.7%) | **73.92** | 58.14 | 96.25 | 90.0 | 10759.5 | 338253.8 | 260.58 |
| inkling2mini-ud-iq4xs-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 139.4 | 38.2 | 16/18 (88.9%) | **92.15** | 88.37 | 92.5 | 100.0 | 5291.9 | 231683.2 | 246.57 |

## Manuel Inceleme Senaryolari (Ana Skora Dahil Degil)

| Model | Case | Run | Manuel Puan | Cikti Dosyasi | Puan Dosyasi |
| :--- | :--- | :---: | :---: | :--- | :--- |
| groot-64k | 18_voxel_pagoda_3d | run_1 | Bekliyor | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/groot-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/groot-64k/18_voxel_pagoda_3d/run_1/manual_score.json` |
| groot-q4km-64k | 18_voxel_pagoda_3d | run_1 | Bekliyor | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/groot-q4km-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/groot-q4km-64k/18_voxel_pagoda_3d/run_1/manual_score.json` |
| inkling2mini-gsq-rco-iq3s-64k | 18_voxel_pagoda_3d | run_1 | Bekliyor | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/inkling2mini-gsq-rco-iq3s-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/inkling2mini-gsq-rco-iq3s-64k/18_voxel_pagoda_3d/run_1/manual_score.json` |
| gemma4-q4kxl-64k | 18_voxel_pagoda_3d | run_1 | Bekliyor | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/gemma4-q4kxl-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/gemma4-q4kxl-64k/18_voxel_pagoda_3d/run_1/manual_score.json` |
| inkling2mini-ud-iq4xs-64k | 18_voxel_pagoda_3d | run_1 | Bekliyor | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/inkling2mini-ud-iq4xs-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/inkling2mini-ud-iq4xs-64k/18_voxel_pagoda_3d/run_1/manual_score.json` |
