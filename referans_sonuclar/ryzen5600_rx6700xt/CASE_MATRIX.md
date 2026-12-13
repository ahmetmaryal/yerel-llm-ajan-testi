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
