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
