# Local Agent Bench - Genel Liderlik Tablosu

- **Son Guncelleme:** 2026-12-13 17:33:45
- **Toplam Kayitli Kosu:** 8

## Model Bazli En Guncel Sonuclar

| Model | Tarih | KV | Context | Prefill (t/s) | Decode (t/s) | Pass Rate | Agirlikli Skor | Coding | Daily | General | Ort. Out Token | Ort. Toplam Token | Ort. Sure (s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| inkling2mini-ud-iq4xs-64k | 2026-12-13 07:02 (18/18) | q8_0 | 65536 | 139.4 | 38.2 | 16/18 (88.9%) | **92.2** | 88.4 | 92.5 | 100.0 | 5292 | 231683 | 246.6 |
| inkling2mini-gsq-rco-iq3s-64k | 2026-12-13 07:02 (18/18) | q8_0 | 65536 | 284.1 | 41.0 | 15/18 (83.3%) | **87.7** | 88.4 | 75.0 | 96.2 | 5392 | 218013 | 201.2 |
| groot-q4km-64k | 2026-12-13 07:02 (18/18) | q8_0 | 65536 | 364.2 | 72.6 | 14/18 (77.8%) | **85.3** | 88.4 | 69.5 | 91.2 | 10337 | 366007 | 220.4 |
| groot-64k | 2026-12-13 07:02 (18/18) | q8_0 | 65536 | 190.8 | 71.7 | 14/18 (77.8%) | **84.7** | 88.4 | 69.8 | 88.8 | 10585 | 340004 | 234.2 |
| gemma4-q4kxl-64k | 2026-12-13 07:02 (18/18) | int8 | 65536 | 262.0 | 64.0 | 12/18 (66.7%) | **73.9** | 58.1 | 96.2 | 90.0 | 10760 | 338254 | 260.6 |

## Tum Kosu Gecmisi

| Tarih | Model | Case | KV | Context | Prefill (t/s) | Decode (t/s) | Pass Rate | Agirlikli Skor | Coding | Daily | General | Ort. Out Token | Ort. Sure (s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 2026-12-13 16:46 | gemma4-q4kxl-64k | 5 | int8 | 65536 | 294.0 | 70.5 | 1/1 (100.0%) | 100.0 | 100.0 | - | - | 14966 | 285.2 |
| 2026-12-13 16:46 | groot-q4km-64k | 1 | q8_0 | 65536 | 229.4 | 80.0 | 1/1 (100.0%) | 100.0 | 100.0 | - | - | 15107 | 224.3 |
| 2026-12-13 16:46 | groot-64k | 5 | q8_0 | 65536 | 152.4 | 68.6 | 1/2 (50.0%) | 68.2 | 100.0 | - | 30.0 | 18780 | 389.9 |
| 2026-12-13 07:02 | inkling2mini-ud-iq4xs-64k | 19 | q8_0 | 65536 | 139.4 | 38.2 | 16/18 (88.9%) | 92.2 | 88.4 | 92.5 | 100.0 | 5292 | 246.6 |
| 2026-12-13 07:02 | inkling2mini-gsq-rco-iq3s-64k | 19 | q8_0 | 65536 | 284.1 | 41.0 | 15/18 (83.3%) | 87.7 | 88.4 | 75.0 | 96.2 | 5392 | 201.2 |
| 2026-12-13 07:02 | groot-q4km-64k | 19 | q8_0 | 65536 | 364.2 | 72.6 | 14/18 (77.8%) | 85.3 | 88.4 | 69.5 | 91.2 | 10337 | 220.4 |
| 2026-12-13 07:02 | groot-64k | 19 | q8_0 | 65536 | 190.8 | 71.7 | 14/18 (77.8%) | 84.7 | 88.4 | 69.8 | 88.8 | 10585 | 234.2 |
| 2026-12-13 07:02 | gemma4-q4kxl-64k | 19 | int8 | 65536 | 262.0 | 64.0 | 12/18 (66.7%) | 73.9 | 58.1 | 96.2 | 90.0 | 10760 | 260.6 |

## Case Bazli Skor Matrisi

| Model | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 19 | Ort. Skor |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `inkling2mini-ud-iq4xs-64k` | 100 | 0 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 70 | 100 | **92.8** (18/18) |
| `inkling2mini-gsq-rco-iq3s-64k` | 100 | 0 | 85 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 0 | 100 | **88.1** (18/18) |
| `groot-q4km-64k` | 100 | 0 | 65 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 8 | 70 | **85.7** (18/18) |
| `groot-64k` | 100 | 0 | 55 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 9 | 70 | **85.2** (18/18) |
| `gemma4-q4kxl-64k` | 100 | 0 | 60 | 100 | 0 | 100 | 50 | 100 | 100 | 100 | 100 | 0 | 75 | 100 | 100 | 100 | 85 | 100 | **76.1** (18/18) |

### Senaryo Kodlari
- **01**: `01_detail_code` (coding)
- **02**: `02_ctx35k_code` (coding)
- **03**: `03_repo200k_compact` (general)
- **04**: `04_tools_web` (daily)
- **05**: `05_mcp_rea` (coding)
- **06**: `06_weird_files` (daily)
- **07**: `07_hard_algo` (coding)
- **08**: `08_multi_role` (coding)
- **09**: `09_debug_cascade` (coding)
- **10**: `10_refactor_arch` (coding)
- **11**: `11_git_bisect_regress` (coding)
- **12**: `12_concurrency_race` (coding)
- **13**: `13_large_monolith_overhaul` (coding)
- **14**: `14_tricky_incident_trap` (general)
- **15**: `15_dynamic_ctx_compact` (general)
- **16**: `16_impossible_request` (general)
- **17**: `17_turkish_morph_and_grammar` (daily)
- **19**: `19_turkish_comprehension_and_reasoning` (daily)

## Manuel Inceleme Senaryolari (Kisisel Degerlendirme - Genel Ortalamaya Dahil Degil)

| Model | Senaryo | Run | Puan | Cikti Dosyasi | Puan Dosyasi | Not |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| `gemma4-q4kxl-64k` | `18_voxel_pagoda_3d` | run_1 | **5** | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/gemma4-q4kxl-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/gemma4-q4kxl-64k/18_voxel_pagoda_3d/run_1/manual_score.json` | Partikül efektlerini doğru yapabilmiş sadece sahne bozuk |
| `groot-64k` | `18_voxel_pagoda_3d` | run_1 | **0** | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/groot-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/groot-64k/18_voxel_pagoda_3d/run_1/manual_score.json` | Render motoru yanlış |
| `groot-q4km-64k` | `18_voxel_pagoda_3d` | run_1 | **0** | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/groot-q4km-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/groot-q4km-64k/18_voxel_pagoda_3d/run_1/manual_score.json` | Render motoru yanlış |
| `inkling2mini-gsq-rco-iq3s-64k` | `18_voxel_pagoda_3d` | run_1 | **35** | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/inkling2mini-gsq-rco-iq3s-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/inkling2mini-gsq-rco-iq3s-64k/18_voxel_pagoda_3d/run_1/manual_score.json` | Yeri yapamamış, kale penceresi kapısı yok ve çatıların kıvrımları kötü |
| `inkling2mini-ud-iq4xs-64k` | `18_voxel_pagoda_3d` | run_1 | **45** | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/inkling2mini-ud-iq4xs-64k/18_voxel_pagoda_3d/run_1/artifacts/pagoda.html` | `/home/ahmet/ai/local-agent-bench/results/20261213_070205/inkling2mini-ud-iq4xs-64k/18_voxel_pagoda_3d/run_1/manual_score.json` | Pencere kapı düzgün değil, çatı köşeleri bozuk, cisimler iç içe |
