## Case Bazli Skor Matrisi

| Model | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 19 | 20 | 21 | Ort. Skor |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `groot-q4km-128k` | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 100 | - | - | - | - | - | **100.0** (1/20) |
| `inkling2mini-gsq-rco-iq3s-128k` | - | 100 | 100 | - | - | - | - | - | - | - | - | - | - | - | 100 | - | - | - | - | - | **100.0** (3/20) |
| `inkling2mini-ud-iq4xs-64k` | 100 | 50 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 60 | 100 | 100 | 0 | 100 | - | - | **89.4** (18/20) |
| `inkling2mini-gsq-rco-iq3s-64k` | 100 | 50 | 100 | 100 | 50 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 0 | 100 | - | - | **88.9** (18/20) |
| `groot-q4km-64k` | 100 | 0 | 72.5 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 95 | 100 | 100 | 8 | 66.5 | - | - | **85.7** (18/20) |
| `groot-64k` | 100 | 0 | 55 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 9 | 70 | - | - | **85.2** (18/20) |
| `gemma4-q4kxl-64k` | 100 | 0 | 65 | 87.5 | 50 | 100 | 100 | 100 | 100 | 100 | 100 | 50 | 58 | 100 | 100 | 100 | 69.5 | 100 | - | - | **82.2** (18/20) |
| `inkling2mini-ud-iq4xs-128k` | - | 0 | 100 | - | - | - | - | - | - | - | - | - | - | - | 100 | - | - | - | - | - | **66.7** (3/20) |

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
- **20**: `20_packaging_and_cross_paths` (coding)
- **21**: `21_re_port_under_compaction` (coding)

## Manuel Inceleme Senaryolari (Kisisel Degerlendirme - Genel Ortalamaya Dahil Degil)

| Model | Senaryo | Run | Puan | Not |
| :--- | :--- | :---: | :---: | :--- |
| `gemma4-q4kxl-64k` | `18_voxel_pagoda_3d` | run_1 | **0** | Görsel çıktı yok |
| `gemma4-q4kxl-64k` | `18_voxel_pagoda_3d` | run_2 | **15** | Ortada çok katlı yapı var kale değil dışarda yer var bahçe değil |
| `groot-64k` | `18_voxel_pagoda_3d` | run_1 | **0** | Render motoru yanlış |
| `groot-q4km-64k` | `18_voxel_pagoda_3d` | run_1 | **0** | Görsel çıktı yok |
| `groot-q4km-64k` | `18_voxel_pagoda_3d` | run_2 | **0** | Görsel çıktı yok |
| `inkling2mini-gsq-rco-iq3s-128k` | `18_voxel_pagoda_3d` | run_1 | **55** | Kale fena değil, bahçe bozuk |
| `inkling2mini-gsq-rco-iq3s-64k` | `18_voxel_pagoda_3d` | run_1 | **60** | Taş duvarlar karmaşık kale yapısı bozuk bahçe |
| `inkling2mini-gsq-rco-iq3s-64k` | `18_voxel_pagoda_3d` | run_2 | **45** | İlginç kale bahçe bozuk |
| `inkling2mini-ud-iq4xs-128k` | `18_voxel_pagoda_3d` | run_1 | **50** | Kale güzel sayılır bahçe eksik |
| `inkling2mini-ud-iq4xs-64k` | `18_voxel_pagoda_3d` | run_1 | **35** | Kale güzel ağaç köprü var ama genel bozuk. |
| `inkling2mini-ud-iq4xs-64k` | `18_voxel_pagoda_3d` | run_2 | **20** | render doğru ortada yapı var evet onun dışı tırt |
