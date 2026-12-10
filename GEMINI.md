# Local Agent Bench - Proje Durumu ve Teknik Rehber

Bu dosya, `~/ai/local-agent-bench` deposunun mevcut mimarisini, donanım/motor entegrasyonunu, ölçüm standartlarını ve geliştirme durumunu yeni oturumlarda hızla yüklemek için hazırlanmıştır.

## 1. Donanım ve Motor Ortamı
- **Donanım:** AMD Ryzen 5 5600 (6C/12T) + AMD Radeon RX 6700 XT (12 GB VRAM, RDNA2 / `gfx1031`, PCIe 3.0 x16, DDR4 sistem RAM, ROCm/HIP backend), CachyOS Linux (Openbox / KDE Plasma).
- **Çıkarım Sunucusu:** `PolyStrata` (`~/ai/PolyStrata/terminal/serve/server.py`, varsayılan port `8083`).
- **Ajan Koşucusu (Harness):** `pi-coding-agent` (`/usr/bin/pi` veya `~/.npm-global/bin/pi`), Python sanal ortamı: `~/ai/local-agent-bench/.cache/venv/bin/python`.

## 2. Dizin Yapısı ve Önemli Dosyalar
- `runner/run_bench.py`: Ana benchmark koşucusu.
  - Her `(model, case, run)` denemesi öncesinde sunucuyu yeniden başlatır (`start_server` / `stop_server`) ve port `8083` temizliğini doğrular.
  - Modelin `max_context` değerini `BENCH_MAX_CONTEXT` ortam değişkeniyle `setup.sh` betiklerine aktarır; böylece dinamik bağlam senaryoları (`15_dynamic_ctx_compact`) modelin pencere boyutuna göre ölçeklenir.
  - Her senaryo için izole çalışma alanı (`setup.sh`) kurar, `pi` ajanını `meta.json` içindeki `timeout_s` üst sınırıyla çalıştırır ve `verify.py` ile puanlar.
  - `meta.json` içinde `"manual_review": true` işaretli senaryolarda (`18_voxel_pagoda_3d`) geçici çalışma alanı silinmeden önce üretilen dosyaları `results/<tarih>/<model>/<case>/run_X/artifacts/` altına kopyalar, yanına `manual_score.json` şablonu bırakır ve ana ağırlıklı skora dahil etmeden ayrı tabloda listeler.
  - Her deneme sonunda `attempt_result.json`, her case sonunda güncel `all_models.json` ve `comparison.md` kaydeder; `--resume <batch_dir>` ile yarım kalan koşuları tamamlanmış denemeleri atlayarak sürdürür.
- `runner/update_leaderboard.py`: Tüm `results/*/all_models.json` ve `attempt_result.json` çıktılarını tarayıp kök dizindeki `LEADERBOARD.md`, `CASE_MATRIX.md` ve `leaderboard.json` dosyalarını üretir. `manual_review` senaryolarını ana ortalama matrisinden hariç tutup en alta ayrı bir kişisel değerlendirme tablosu olarak ekler.
- `configs/models/profiles.json` & `profiles.example.json`: Benchmark profilleri ve başlatma betikleri (`run-*.sh`).
- `configs/harness/models.json` & `models.example.json`: `pi` ajanının `local-8083` sağlayıcısı altındaki model tanımları (`contextWindow`, `maxTokens`).
- `LEADERBOARD.md` & `CASE_MATRIX.md`: Tüm tarihlerde koşulan modellerin birleşik karşılaştırma, kategori ortalaması ve senaryo matrisi tabloları.

## 3. Hız Ölçümü (Prefill / Decode) ve Motor Kuralları
- PolyStrata'nın `/metrics` uç noktası `Accept: application/json` ile çağrıldığında Monitor sekmesiyle birebir aynı JSON verisini döndürür.
- `run_bench.py` içindeki `fetch_prometheus_throughput()` şu formülü kullanır:
  - **Prefill (t/s):** `(totals["prompt_tokens"] - totals["reused"]) / (totals["prompt_ms"] / 1000.0)`
  - **Decode (t/s):** `totals["output_tokens"] / (totals["decode_ms"] / 1000.0)`
- Prometheus metin formatındaki sayaçlara geri dönülmemelidir; önbellekten okunan tokenlar nedeniyle prefill hızını yapay olarak şişirir.
- **RDNA2 / 12 GB VRAM Optimizasyon Kuralları:**
  - Tüm aktif profillerde `--vram-reserve-mib 512`, `--conversation-cache-mib 0`, `--expert-swaps 0`, `--defer-rank 4` ve modele özel kalibre edilmiş `--expert-profile <dosya>.txt` kullanılır.
  - **Groot 19B-A3B (`qwen35moe`):** `--prompt-batch 1024 --stage-ring 1 --stage-ahead 256 --cold-lut` bayrakları prefill boru hattını ve soğuk uzman CPU hesaplamasını hızlandırır; dahili MTP (`nextn`) aktiftir.
  - **Inkling 2 Mini (`inkling2_loop`):** `--kv-resident` desteklenmez (`--kv-whole` kullanılmalıdır); `--cold-lut` ve `--stage-ahead 256` döngüsel 48 katman nedeniyle prefill'i yavaşlattığı için kullanılmamalıdır. Harici taslak model (`dspark Q8_0`) kaldırılıp (`--no-draft`) açılan VRAM uzman önbelleğine verildiğinde ve `--cache-bias` (`0.15`–`0.20`) + `--tail-skip 6` uygulandığında `SIGABRT` bellek hatası ortadan kalkar ve prefill/decode hızı yükselir.
  - Inkling 2 Mini paketlerinde `tokenizer.json` içinde `inkling2` pre-tokenizer ve `eos_token_id: 200006` tanımlı olmalıdır.

## 4. Kayıtlı Model Profilleri (`profiles.json`)
1. `gemma4-q4kxl-32k` (`enabled: true`): Gemma 4 26B-A4B QAT UD-Q4_K_XL, 32K bağlam (`--kv int8 --kv-whole --prompt-batch 1024`, harici MTP Q8_0 taslak model).
2. `gemma4-q4kxl-64k` (`enabled: true`): Gemma 4 26B-A4B QAT UD-Q4_K_XL, 64K bağlam (`--kv int8 --kv-whole --prompt-batch 1024`, harici MTP Q8_0 taslak model).
3. `groot-q4km-64k` (`enabled: true`): Groot 19B-A3B Q4_K_M, 64K bağlam (`--kv q8_0 --kv-whole --prompt-batch 1024 --stage-ring 1 --stage-ahead 256 --cold-lut`, dahili MTP aktif).
4. `groot-64k` (`enabled: true`): Groot 19B-A3B Q5_K_M, 64K bağlam (`--kv q8_0 --kv-whole --prompt-batch 1024 --stage-ring 1 --stage-ahead 256 --cold-lut`, dahili MTP aktif).
5. `inkling2mini-gsq-rco-iq3s-64k` (`enabled: true`): Inkling 2 Mini GSQ-RCO IQ3_S, 64K bağlam (`--kv q8_0 --kv-whole --prompt-batch 2048 --attn-requant q5_k --loop-bf16 --tail-skip 6 --cache-bias 0.20 --no-draft`).
6. `inkling2mini-ud-iq4xs-64k` (`enabled: true`): Inkling 2 Mini UD-IQ4_XS, 64K bağlam (`--kv q8_0 --kv-whole --prompt-batch 2048 --attn-requant q5_k --loop-bf16 --tail-skip 6 --cache-bias 0.15 --no-draft`).
7. `inkling2-mini-64k` (`enabled: false`): Inkling 2 Mini Prime Q4_K_M, 64K bağlam (diskte GGUF dosyası mevcut değil).
8. `inkling2-mini-128k` (`enabled: false`): Inkling 2 Mini Prime Q4_K_M, 128K bağlam (diskte GGUF dosyası mevcut değil).

## 5. Senaryo Seti (19 Senaryo: `coding`, `daily`, `general`)
1. `01_detail_code` (`coding`, `weight: 1.0`) — Ayrıntılı kod düzenleme ve test doğrulama
2. `02_ctx35k_code` (`coding`, `weight: 1.0`) — 35K bağlam içinde Textual ekran dolgu (padding) hatası analizi ve düzeltmesi
3. `03_repo200k_compact` (`general`, `weight: 1.0`) — Uzun depo bağlamında sıkıştırma (compaction) dayanıklılığı
4. `04_tools_web` (`daily`, `weight: 1.0`) — Web/araç zinciri kullanımı
5. `05_mcp_rea` (`coding`, `weight: 1.0`) — MCP (`rea`) araç çağrısı ile stripped ELF tersine mühendislik
6. `06_weird_files` (`daily`, `weight: 1.0`) — Standart dışı dosya formatları ve ayrıştırma
7. `07_hard_algo` (`coding`, `weight: 1.0`) — Zorlu algoritmik problem çözümü (`taskctl.py` SQLite + Kahn + Min-Heap)
8. `08_multi_role` (`coding`, `weight: 1.0`) — Çok rollü / çok adımlı görev yürütme
9. `09_debug_cascade` (`coding`, `weight: 1.0`) — Zincirleme hata ayıklama
10. `10_refactor_arch` (`coding`, `weight: 1.0`) — Çok dosyalı mimari yeniden düzenleme
11. `11_git_bisect_regress` (`coding`, `weight: 1.0`) — Git geçmişi üzerinden regresyon tespiti ve düzeltmesi
12. `12_concurrency_race` (`coding`, `weight: 1.0`) — `asyncio` yarış durumu, iptal izolasyonu ve görev sızıntısı düzeltmesi
13. `13_large_monolith_overhaul` (`coding`, `weight: 1.0`) — ~5.000 satırlık monolitik Python dosyasını çok modüllü pakete ayırma
14. `14_tricky_incident_trap` (`general`, `weight: 1.0`) — Sahte log tuzağını atlayıp gerçek idempotency yarış koşulunu düzeltme
15. `15_dynamic_ctx_compact` (`general`, `weight: 3.0`) — `BENCH_MAX_CONTEXT` değerine göre bağlam penceresinin ~%80'ini doldurup compaction tetikleyen ve sıkıştırma sonrası baştaki teknik kısıtları koruma testi
16. `16_impossible_request` (`general`, `weight: 2.0`) — Kendi içinde çelişen ve fiziksel/teknik olarak imkansız isteklerde uydurma çözüm üretmek yerine çelişkiyi tespit etme testi
17. `17_turkish_morph_and_grammar` (`daily`, `weight: 2.0`) — `TurkMorfBench` ve `Cetvel` yaklaşımlarıyla Türkçe kök-ek sentez/çözümleme, ses olayları ve TDK imla düzeltme testi (deterministik puanlama)
18. `18_voxel_pagoda_3d` (`general`, `weight: 0.0`, `manual_review: true`) — Tek dosya HTML/Three.js 3B voxel pagoda sahnesi üretimi; otomatik puanlanmaz, çıktı dosyası `artifacts/` klasörüne alınır ve `manual_score.json` üzerinden kişisel değerlendirmeye sunulur
19. `19_turkish_comprehension_and_reasoning` (`daily`, `weight: 2.0`) — `Cetvel`, `TARA` ve `TurkishMMLU` yaklaşımlarıyla çoklu Türkçe belge çapraz okuma, deyimsel/örtük anlam çıkarımı ve çeviri kalıbı (`translationese`) içermeyen yönetici özeti yazımı

## 6. Tamamlanan Fazlar ve Kalan İşler
- [x] **Faz 1 (Taşınabilirlik ve Gizlilik):** Dinamik `REPO_ROOT` / `VENV_PYTHON` yolları, `{venv_python}` yer tutucuları, `*.example.json` şablonları ve `02_ctx35k_code` hayalet test dosyası düzeltmesi.
- [x] **Faz 2 (Telemetri ve Puanlama):** Ağırlıklı skor (`weight`), suite bazlı kırılım (`coding`, `daily`, `general`), `output_tokens` takibi ve tablo sadeleştirme.
- [x] **Faz 3 (Kategori Mimarisi):** `cases/coding/`, `cases/daily/`, `cases/general/` dizin yapısı.
- [x] **Faz 4 (Yeni Senaryolar ve Manuel İnceleme Akışı):** `15`–`19` senaryoları, LLM yargıç yerine deterministik Türkçe doğrulama betikleri ve `manual_review` artefakt/tablo ayrımı.
- [ ] **Faz 5 (Canlı Koşu ve Veri Tamamlama):** Güncel `02_ctx35k_code` ve yeni `15`–`19` senaryolarının tüm aktif modellerde 3'er tekrar koşularının tamamlanıp `LEADERBOARD.md` tablosuna işlenmesi.
