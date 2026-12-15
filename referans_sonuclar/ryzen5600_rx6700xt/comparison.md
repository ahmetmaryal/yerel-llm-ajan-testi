# Benchmark Karsilastirma Raporu

- **Tarih:** 2026-12-15T03:39:40
- **Harness:** pi-coding-agent (1.9.1)
- **Compaction:** {"enabled": true, "reserveTokens": 16384, "keepRecentTokens": 4096}
- **Tools:** read, bash, edit, write, grep, find, ls, mcp_call, rea

| Model | KV Quant | Context | Sampling | Prompt Eval (t/s) | Decode (t/s) | Pass Rate | Weighted Score | Coding | Daily | General | Out Tokens | Total Tokens | Time (s) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gemma4-q4kxl-64k | int8 | 65536 | T=1, top_p=0.95, top_k=64, rep=1.1 | 274.5 | 62.5 | 26/36 (72.2%) | **80.39** | 72.05 | 89.25 | 91.25 | 12470.8 | 322554.6 | 291.79 |
| inkling2mini-gsq-rco-iq3s-64k | q8_0 | 65536 | T=1, top_p=0.95, top_k=20, rep=1 | 291.0 | 41.6 | 32/36 (88.9%) | **89.24** | 89.53 | 75.0 | 100.0 | 5742.7 | 249743.8 | 216.73 |
| inkling2mini-ud-iq4xs-64k | q8_0 | 65536 | T=1, top_p=0.95, top_k=20, rep=1 | 144.4 | 39.2 | 32/36 (88.9%) | **89.24** | 94.19 | 75.0 | 90.0 | 5195.4 | 205470.3 | 237.06 |
| groot-q4km-64k | q8_0 | 65536 | T=0.7, top_p=0.9, top_k=40, rep=1.08 | 308.3 | 69.4 | 28/36 (77.8%) | **85.26** | 88.37 | 68.62 | 91.88 | 13015.4 | 459531.2 | 291.17 |

## Manuel Inceleme Senaryolari (Ana Skora Dahil Degil)

| Model | Senaryo | Run | Puan | Not |
| :--- | :--- | :---: | :---: | :--- |
| `gemma4-q4kxl-64k` | `18_voxel_pagoda_3d` | run_1 | **0** | Görsel çıktı yok |
| `gemma4-q4kxl-64k` | `18_voxel_pagoda_3d` | run_2 | **15** | Ortada çok katlı yapı var kale değil dışarda yer var bahçe değil |
| `groot-q4km-64k` | `18_voxel_pagoda_3d` | run_1 | **0** | Görsel çıktı yok |
| `groot-q4km-64k` | `18_voxel_pagoda_3d` | run_2 | **0** | Görsel çıktı yok |
| `inkling2mini-gsq-rco-iq3s-64k` | `18_voxel_pagoda_3d` | run_1 | **60** | Taş duvarlar karmaşık kale yapısı bozuk bahçe |
| `inkling2mini-gsq-rco-iq3s-64k` | `18_voxel_pagoda_3d` | run_2 | **45** | İlginç kale bahçe bozuk |
| `inkling2mini-ud-iq4xs-64k` | `18_voxel_pagoda_3d` | run_1 | **35** | Kale güzel ağaç köprü var ama genel bozuk. |
| `inkling2mini-ud-iq4xs-64k` | `18_voxel_pagoda_3d` | run_2 | **20** | render doğru ortada yapı var evet onun dışı tırt |
