# Proje Mimari ve Teknik Rehber

Bu belge, deponun teknik mimarisini, ölçüm standartlarını ve senaryo kurallarını özetler.

## 1. Altyapı Bileşenleri
- **Çıkarım Sunucusu:** OpenAI uyumlu `/v1/chat/completions` ve JSON `/metrics` uç noktası sağlayan yerel sunucu (varsayılan port `8083`).
- **Ajan Koşucusu (Harness):** `pi-coding-agent` (`bash`, `read`, `write`, `edit`, `grep`, `find`, `ls`, `mcp_call`, `rea`).
- **Tek Ayar Kaynağı Hedefi (`configs/models/profiles.json`):** Model parametreleri (`model_id`, `max_context`, `kv_cache_quant`, `prompt_batch`, `threads`) `profiles.json` içinde `metadata` altında tutulur. `start_script` bayrakları (`--ctx` / `--max-context`, `--chunk`, `--threads`) ve `configs/harness/models.json` kayıtları (`id`, `contextWindow`, `maxTokens`) bu profillerle birebir eşleşmelidir.
- **Yürütücü (`runner/run_bench.py`):**
  - Proje kökünü `Path(__file__).resolve().parents[1]` ile dinamik çözümler; prompt şablonlarındaki `{venv_python}` ve `{repo_root}` yer tutucularını çalışma anında doldurur.
  - `start_script` içinden `--max-context` veya `--ctx` bayrağını okur; bulamazsa `profiles.json` içindeki `metadata.max_context` değerine düşer.
  - Her deneme öncesi sunucuyu yeniden başlatır ve `BENCH_MAX_CONTEXT` ortam değişkenini senaryonun `setup.sh` betiğine aktarır.
  - `"manual_review": true` işaretli senaryolarda çalışma alanı temizlenmeden önce çıktıları `results/<tarih>/<model>/<case>/run_X/artifacts/` altına kopyalar ve `manual_score.json` şablonu oluşturur.
- **Tablo Üretici (`runner/update_leaderboard.py`):**
  - `results/*/all_models.json` ve `attempt_result.json` verilerini birleştirerek ağırlıklı kategori puanlarını hesaplar, `manual_review` senaryolarını ayrı tabloya ayırır.

## 2. Veri Hijyeni ve Depo Kuralları
- Ham koşu çıktıları (`results/`), geçici çalışma alanları (`cases/*/*/workspace/`), doğrulama anahtarları (`cases/*/*/expected/`), Python önbellekleri (`.cache/`, `__pycache__/`) ve yerel makine yolları içeren `profiles.json` / `models.json` dosyaları `.gitignore` ile takip dışı tutulur.
- Repoda yalnızca `*.example.json` şablonları, kaynak kodlar ve `referans_sonuclar/` altındaki özet Markdown/JSON tabloları saklanır.
- Yeni batch öncesi `scripts/gece.fish`; `results/<batch>/commit.txt`, `maxtokens.json`, `maxTokens` eşitliği ve `git diff` kontrollerini yapar (`FORCE=1` ile atlanır).

## 3. Ölçüm Amacı ve Senaryo Ayrımı
- Benchmarkın amacı donanım dayanıklılık testi değil, modellerin ve farklı kuantizasyonların/imatrixlerin **kalite ve kullanılabilirlik** (skor, düşünme/output token sayısı, toplam görev süresi) karşılaştırmasıdır.
- Ardışık altyapı çökmeleri (GPU bellek hatası vb.) kullanılabilirlik sinyali sayılır: aynı run üç kez çökerse 0 puanlanır ve `infra_failed` işaretlenir; çökme sayaçları run klasöründeki `crashes.txt` içinde tutulur.
- Compaction dayanıklılığı ayrı senaryolarda (`03_repo200k_compact`, `15_dynamic_ctx_compact`, `21_re_port_under_compaction`) ölçülür; diğer görevler sıkıştırma baskısından ayrı yorumlanır.
- Toplam senaryo sayısı 21'dir (20 otomatik + 1 manuel: `18_voxel_pagoda_3d`).

## 4. Hız Ölçümü (Prefill / Decode)
- Sunucunun `/metrics` uç noktası `Accept: application/json` başlığıyla sorgulanır:
  - **Prefill (t/s):** `(totals["prompt_tokens"] - totals["reused"]) / (totals["prompt_ms"] / 1000.0)`
  - **Decode (t/s):** `totals["output_tokens"] / (totals["decode_ms"] / 1000.0)`
- Önbellekten okunan tokenlar (`reused`) prefill hızını yapay şişirmemesi için çıkarılır.
