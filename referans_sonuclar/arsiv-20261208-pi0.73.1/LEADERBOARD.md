# Local Agent Bench - Genel Liderlik Tablosu

- **Son Guncelleme:** 2026-12-11 23:31:56
- **Toplam Kayitli Kosu:** 9

## Model Bazli En Guncel Sonuclar

| Model | Tarih | KV | Context | Prefill (t/s) | Decode (t/s) | Pass Rate | Agirlikli Skor | Coding | Daily | General | Ort. Out Token | Ort. Toplam Token | Ort. Sure (s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| groot-64k | 2026-12-11 06:06 (18/18) | q8_0 | 65536 | 146.2 | 52.8 | 14/18 (77.8%) | **84.8** | 88.4 | 67.5 | 90.8 | 9595 | 289394 | 297.1 |
| groot-q4km-64k | 2026-12-08 21:08 (14/18) | q8_0 | 65536 | 455.8 | 73.1 | 32/42 (76.2%) | **82.5** | 81.7 | 100.0 | 72.2 | 10023 | 403321 | 229.6 |
| inkling2mini-ud-iq4xs-64k | 2026-12-08 21:08 (14/18) | q8_0 | 65536 | 2668.9 | 38.8 | 34/42 (81.0%) | **81.1** | 80.6 | 83.3 | 81.3 | 6273 | 274780 | 283.9 |
| inkling2mini-gsq-rco-iq3s-64k | 2026-12-08 21:08 (14/18) | q8_0 | 65536 | 3330.1 | 36.6 | 30/42 (71.4%) | **78.6** | 71.6 | 100.0 | 91.7 | 5902 | 324485 | 284.1 |
| gemma4-q4kxl-64k | 2026-12-08 21:08 (14/18) | int8 | 65536 | 3970.2 | 63.7 | 28/42 (66.7%) | **75.0** | 72.6 | 95.8 | 68.8 | 14067 | 554219 | 347.8 |
| gemma4-q4kxl-32k | 2026-12-08 12:39 (14/18) | int8 | 32768 | 4341.3 | 65.8 | 19/39 (48.7%) | **55.2** | 46.5 | 87.5 | 66.5 | 9653 | 257899 | 272.4 |

## Tum Kosu Gecmisi

| Tarih | Model | Case | KV | Context | Prefill (t/s) | Decode (t/s) | Pass Rate | Agirlikli Skor | Coding | Daily | General | Ort. Out Token | Ort. Sure (s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 2026-12-11 23:27 | groot-64k | 1 | q8_0 | 65536 | 108.7 | 64.9 | 1/1 (100.0%) | 100.0 | - | - | 100.0 | 4481 | 102.0 |
| 2026-12-11 06:06 | groot-64k | 19 | q8_0 | 65536 | 146.2 | 52.8 | 14/18 (77.8%) | 84.8 | 88.4 | 67.5 | 90.8 | 9595 | 297.1 |
| 2026-12-11 05:58 | groot-64k | 2 | q8_0 | 65536 | 147.6 | 55.9 | 2/2 (100.0%) | 100.0 | - | 100.0 | 100.0 | 2906 | 91.0 |
| 2026-12-08 21:08 | groot-64k | 14 | q8_0 | 65536 | 3315.1 | 69.8 | 35/42 (83.3%) | 86.8 | 87.9 | 100.0 | 71.5 | 10680 | 249.2 |
| 2026-12-08 21:08 | groot-q4km-64k | 14 | q8_0 | 65536 | 455.8 | 73.1 | 32/42 (76.2%) | 82.5 | 81.7 | 100.0 | 72.2 | 10023 | 229.6 |
| 2026-12-08 21:08 | inkling2mini-ud-iq4xs-64k | 14 | q8_0 | 65536 | 2668.9 | 38.8 | 34/42 (81.0%) | 81.1 | 80.6 | 83.3 | 81.3 | 6273 | 283.9 |
| 2026-12-08 21:08 | inkling2mini-gsq-rco-iq3s-64k | 14 | q8_0 | 65536 | 3330.1 | 36.6 | 30/42 (71.4%) | 78.6 | 71.6 | 100.0 | 91.7 | 5902 | 284.1 |
| 2026-12-08 21:08 | gemma4-q4kxl-64k | 14 | int8 | 65536 | 3970.2 | 63.7 | 28/42 (66.7%) | 75.0 | 72.6 | 95.8 | 68.8 | 14067 | 347.8 |
| 2026-12-08 12:39 | gemma4-q4kxl-32k | 14 | int8 | 32768 | 4341.3 | 65.8 | 19/39 (48.7%) | 55.2 | 46.5 | 87.5 | 66.5 | 9653 | 272.4 |

## Case Bazli Skor Matrisi

| Model | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 19 | Ort. Skor |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `inkling2mini-ud-iq4xs-64k` | 100 | - | 89.3 | 66.7 | 100 | 100 | 33.3 | 100 | 100 | 100 | 100 | 100 | 100 | 73.3 | - | - | - | - | **89.4** (13/18) |
| `inkling2mini-gsq-rco-iq3s-64k` | 100 | - | 83.3 | 100 | 100 | 100 | 0 | 66.7 | 100 | 100 | 100 | 100 | 100 | 100 | - | - | - | - | **88.5** (13/18) |
| `groot-q4km-64k` | 100 | - | 44.3 | 100 | 100 | 100 | 33.3 | 100 | 100 | 100 | 100 | 66.7 | 100 | 100 | - | - | - | - | **88.0** (13/18) |
| `groot-64k` | 100 | 0 | 63 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 0 | 70 | **85.2** (18/18) |
| `gemma4-q4kxl-64k` | 100 | - | 54.3 | 91.7 | 100 | 100 | 83.3 | 100 | 100 | 100 | 100 | 33.3 | 56.7 | 83.3 | - | - | - | - | **84.8** (13/18) |
| `gemma4-q4kxl-32k` | 66.7 | 0 | 49.7 | 75 | 33.3 | 100 | 62.5 | 100 | 100 | 100 | 100 | 0 | 0 | 83.3 | - | - | - | - | **62.2** (14/18) |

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
| `groot-64k` | `18_voxel_pagoda_3d` | run_1 | **0** | `/home/ahmet/ai/local-agent-bench/results/20261211_060621/groot-64k/18_voxel_pagoda_3d/run_1/artifacts/classes.txt` | `/home/ahmet/ai/local-agent-bench/results/20261211_060621/groot-64k/18_voxel_pagoda_3d/run_1/manual_score.json` | düzgün render bile yapamadı, yapsaydı bile kötü bi tasarım yapmış |
