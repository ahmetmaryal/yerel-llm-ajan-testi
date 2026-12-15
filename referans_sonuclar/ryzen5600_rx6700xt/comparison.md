# Benchmark Karsilastirma Raporu

- **Tarih:** 2026-12-15T05:29:30
- **Harness:** pi-coding-agent (1.9.1)
- **Compaction:** {"enabled": true, "reserveTokens": 16384, "keepRecentTokens": 4096}
- **Tools:** read, bash, edit, write, grep, find, ls, mcp_call, rea

| Model | KV Quant | Context | Sampling | Prompt Eval (t/s) | Decode (t/s) | Pass Rate | Weighted Score | Coding | Daily | General | Out Tokens | Total Tokens | Time (s) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| inkling2mini-gsq-rco-iq3s-128k | q8_0 | 131072 | T=1, top_p=0.95, top_k=20, rep=1 | 206.6 | 39.9 | 1/1 (100.0%) | **100.0** | - | - | 100.0 | 2724 | 238851 | 173.63 |
| inkling2mini-ud-iq4xs-128k | q8_0 | 131072 | T=1, top_p=0.95, top_k=20, rep=1 | 92.2 | 37.9 | 1/1 (100.0%) | **100.0** | - | - | 100.0 | 2022 | 67589 | 155.39 |

## Manuel Inceleme Senaryolari (Ana Skora Dahil Degil)

| Model | Senaryo | Run | Puan | Not |
| :--- | :--- | :---: | :---: | :--- |
| `inkling2mini-gsq-rco-iq3s-128k` | `18_voxel_pagoda_3d` | run_1 | **55** | Kale fena değil, bahçe bozuk |
| `inkling2mini-ud-iq4xs-128k` | `18_voxel_pagoda_3d` | run_1 | **50** | Kale güzel sayılır bahçe eksik |
