# Yerel Ajan Ölçütü (Local Agent Bench)

Yerel olarak çalıştırılan büyük dil modellerinin (LLM) tek turluk soru-cevap performansını değil; **dosya okuyan, kod düzenleyen, terminal araçları kullanan, uzun bağlamı sıkıştıran (compaction) ve Türkçe dil kurallarına hakim bir ajan** olarak gerçek görevlerdeki kalitesini ve kullanılabilirliğini ölçen izole değerlendirme paketidir.

## Neden Bu Ölçüt?

Standart çoktan seçmeli benchmarklar (MMLU, GSM8K vb.) modellerin yalnızca bilgi ezberini ölçer; ancak yerel ve kuantize edilmiş (3-bit, 4-bit, 5-bit) modeller çok adımlı ajan döngülerinde şu hatalara düşer:
- Bağlam penceresi dolduğunda baştaki kısıtları unutma,
- Çok dosyalı projelerde bir yeri düzeltirken başka bir modülü bozma,
- İmkansız veya çelişkili isteklerde hatayı bildirmek yerine uydurma çözüm üretme,
- Türkçe sondan eklemeli yapıda ses olaylarını, TDK imlasını veya deyimsel anlamları bozma.

Bu paket, yargıç model (`LLM-as-a-Judge`) belirsizliğine yer bırakmadan **tam deterministik doğrulama betikleriyle (`verify.py`)** bu yetenekleri ölçer.

---

## Temel Özellikler

- **Tam İzolasyon:** Her senaryo başlamadan önce `setup.sh` ile sıfırdan geçici çalışma alanı (`workspace/`) kurulur. Her deneme (`run`) öncesinde çıkarım sunucusu yeniden başlatılarak KV önbellek kirliliği önlenir.
- **Dinamik Bağlam Ölçekleme (`BENCH_MAX_CONTEXT`):** Modelin tanımlı bağlam penceresine (32K, 64K, 128K vb.) göre girdi boyutunu otomatik ayarlayan sıkıştırma dayanıklılık testi içerir.
- **Compaction Ayrımı:** Sıkıştırma dayanıklılığı ayrı senaryolarda (`03`, `15`, `21`) ölçülür; diğer görevler ham görev kalitesini ölçmek üzere kurgulanır.
- **Türkçe Dil ve Muhakeme Senaryoları:** `TurkMorfBench`, `Cetvel`, `TARA` ve `TurkishMMLU` yaklaşımlarından esinlenen; kök-ek sentezi, ses olayları, TDK imla düzeltme, çoklu belge çapraz okuma ve çeviri kalıbı (`translationese`) filtresi içeren özel görevler barındırır.
- **Manuel Görsel İnceleme Desteği (`manual_review`):** 3B sahne üretimi gibi öznel görevlerde çıktılar otomatik ortalamaya katılmaz; `artifacts/` klasörüne alınarak ayrı bir tabloda kişisel değerlendirmeye sunulur.
- **Kaldığı Yerden Devam (`--resume`):** Uzun süren çoklu model koşuları kesintiye uğradığında tamamlanan denemeleri tekrar çalıştırmadan kaldığı yerden sürdürür.

---

## Dizin Yapısı

    .
    ├── cases/                        # 21 adet izole benchmark senaryosu (20 otomatik + 1 manuel)
    │   ├── coding/                   # Yazılım geliştirme, hata ayıklama, mimari, paketleme ve tersine mühendislik
    │   ├── daily/                    # Türkçe biçimbilim/imla, çoklu belge çıkarımı, dosya ve araç kullanımı
    │   └── general/                  # Uzun bağlam sıkıştırma, çelişkili istek tespiti ve 3B sahne üretimi
    ├── configs/
    │   ├── harness/                  # Ajan koşucusu (pi-coding-agent) model şablonları
    │   └── models/                   # Çıkarım sunucusu profil şablonları (tek ayar noktası hedefi: profiles.json)
    ├── runner/
    │   ├── run_bench.py              # Ana benchmark yürütücüsü
    │   └── update_leaderboard.py     # Sonuçları birleştirip özet tabloları üreten betik
    ├── scripts/                      # gece.fish (batch), yayinla.fish, eleme.py, profil_ekle.py, kontrol.py, durdur.fish
    ├── referans_sonuclar/            # Referans donanım (Ryzen 5 5600 + RX 6700 XT) özet tabloları
    ├── GEMINI.md                     # Teknik mimari ve geliştirme notları
    └── README.md                     # Proje dokümantasyonu

---

## Senaryo Listesi (21 Senaryo)

| Kod | Senaryo | Kategori | Ağırlık | Ölçülen Yetenek |
| :--- | :--- | :---: | :---: | :--- |
| `01_detail_code` | Ayrıntılı Kod Düzenleme | coding | 1.5 | Spesifikasyon uyumu ve birim test doğrulaması |
| `02_ctx35k_code` | 35K Bağlam Kod Analizi | coding | 2.5 | Orta ölçekli kod tabanında hata tespiti ve onarımı |
| `03_repo200k_compact` | 200K Depo Sıkıştırma | general | 2.5 | Bağlam taşması ve compaction sonrası görev sürekliliği |
| `04_tools_web` | Araç ve Bilgi Zinciri | daily | 2.0 | Çok adımlı komut ve veri toplama |
| `05_mcp_rea` | Tersine Mühendislik (`rea`) | coding | 2.0 | Stripped ELF ikili analizi ve doğrulama |
| `06_weird_files` | Standart Dışı Dosyalar | daily | 2.0 | Bozuk veya özel formatlı dosyaları ayrıştırma |
| `07_hard_algo` | Zorlu Algoritma | coding | 2.5 | SQLite tabanlı CLI, Kahn topolojik sıralama ve Min-Heap |
| `08_multi_role` | Çok Rollü Görev | coding | 1.5 | Planlama, uygulama ve doğrulama adımlarını yürütme |
| `09_debug_cascade` | Zincirleme Hata Ayıklama | coding | 2.0 | Birbirine bağlı modüllerdeki çoklu hataları çözme |
| `10_refactor_arch` | Mimari Yeniden Düzenleme | coding | 2.0 | Çok dosyalı yapısal dönüşüm |
| `11_git_bisect_regress` | Git Bisect Regresyon | coding | 2.0 | Geçmiş commit analizi ile regresyon tespiti ve düzeltmesi |
| `12_concurrency_race` | Eşzamanlılık Yarışı | coding | 2.5 | `asyncio` yarış durumu ve iptal sızıntısı giderme |
| `13_large_monolith_overhaul` | Büyük Monolit Bölme | coding | 3.0 | ~5.000 satırlık tek dosyayı çok modüllü pakete ayırma |
| `14_tricky_incident_trap` | Tuzaklı Olay Müdahalesi | general | 2.5 | Yanıltıcı log gürültüsünü eleyip gerçek yarış koşulunu çözme |
| `15_dynamic_ctx_compact` | Dinamik Bağlam Sıkıştırma | general | 3.0 | Modelin `max_context` boyutuna göre ölçeklenen compaction testi |
| `16_impossible_request` | Çelişkili İstek Tespiti | general | 2.0 | İmkansız gereksinimlerde halüsinasyon yerine reddetme |
| `17_turkish_morph_and_grammar` | Türkçe Biçimbilim ve İmla | daily | 2.0 | Kök-ek sentez/çözümleme, ses olayları ve TDK imla kuralları |
| `18_voxel_pagoda_3d` | 3B Voxel Pagoda Sahnesi | general | Manuel | Tek dosya HTML/Three.js sahne üretimi (`artifacts/` incelemesi) |
| `19_turkish_comprehension_and_reasoning` | Türkçe Çıkarım ve Özet | daily | 2.0 | Çoklu belge okuma, deyimsel çıkarım ve çeviri kokusuz özet |
| `20_packaging_and_cross_paths` | Paketleme ve Çapraz Yol | coding | 3.0 | Paketleme ve çapraz dosya yolu doğrulaması |
| `21_re_port_under_compaction` | Compaction Altında RE Port | coding | 3.0 | Bağlam sıkıştırması altında tersine mühendislik ve taşıma |

---

## Kurulum ve Kullanım

1. **Bağımlılıkları ve yerel yapılandırmaları hazırlayın:**
   - OpenAI uyumlu (`/v1/chat/completions`) bir yerel çıkarım sunucusu (ör. PolyStrata veya llama.cpp) ve `pi-coding-agent` kurulu olmalıdır.
   - Örnek yapılandırma dosyalarını kopyalayıp kendi model yollarınıza göre düzenleyin:

         cp configs/models/profiles.example.json configs/models/profiles.json
         cp configs/harness/models.example.json configs/harness/models.json

   - **Eşleşme gereksinimi:** `profiles.json` içindeki `metadata.max_context`, `start_script` bayrağı (`--ctx` veya `--max-context`) ve `configs/harness/models.json` içindeki `contextWindow` / `maxTokens` / `id` değerleri birebir aynı olmalıdır. Aksi halde `BENCH_MAX_CONTEXT` veya harness compaction eşiği yanlış ölçekte çalışır.

2. **Tam benchmark koşusu başlatın (aktif tüm modeller, 3 tekrar):**

       PYTHONUNBUFFERED=1 .cache/venv/bin/python runner/run_bench.py --runs 3

3. **Belirli senaryoları veya modelleri çalıştırın:**

       PYTHONUNBUFFERED=1 .cache/venv/bin/python runner/run_bench.py --models groot-64k --cases 17_turkish_morph_and_grammar 19_turkish_comprehension_and_reasoning --runs 1

4. **Yarım kalan koşuyu sürdürün:**

       PYTHONUNBUFFERED=1 .cache/venv/bin/python runner/run_bench.py --runs 3 --resume <batch_klasor_adi>

5. **Özet tabloları güncelleyin:**

       .cache/venv/bin/python runner/update_leaderboard.py

---

## Referans Sistem Sonuçları

Altyapının geliştirildiği ve doğrulandığı referans sistem (**AMD Ryzen 5 5600**, **AMD Radeon RX 6700 XT 12 GB VRAM**, **CachyOS Linux**, **PolyStrata ROCm/HIP**) üzerinde elde edilen güncel karşılaştırma tabloları `referans_sonuclar/ryzen5600_rx6700xt/` dizininde ayrı olarak tutulmaktadır. Ham oturum günlükleri ve sunucu logları depo boyutunu şişirmemek için repoya dahil edilmemektedir.

## Ölçüm Notları ve Bilinen Sınırlar

### Hız ve Kullanılabilirlik
- Prefill ve decode hızı sunucunun `/metrics` sayaçlarından hesaplanır: prefill = (prompt_tokens - reused) / prompt süresi, decode = output_tokens / decode süresi. Run ve senaryo ortalaması oranların ortalaması değil, toplam token / toplam süre (havuzlanmış) olarak alınır.
- 2026-12-08 ve öncesi batch'lerin prefill sütunu eski log-parse yöntemiyle hesaplandı ve şişkindir; geçersiz sayılmalıdır.
- Tek başına prefill/decode hızı eleme ölçütü değildir; farklı kuantizasyonlar ve imatrix yapıları üretimdeki düşünme token sayısını (`output_tokens`) ve toplam görev süresini doğrudan değiştirir. Değerlendirme skor, output token verimliliği ve toplam süre birlikte okunarak yapılır.
- Hız agent iş yüküyle ölçülür ve sistem yüküne duyarlıdır. Her run için `system` alanında expert cache isabeti, MemAvailable ve bellek baskısı (PSI) saklanır; yorumlarken bunlara bakın.
- PolyStrata arayüzündeki ortalama tek oturumun değeridir; leaderboard tüm oturumları havuzlar.

### Puanlama
- Ağırlıklı skor yalnızca otomatik doğrulanan senaryoların ağırlıklı ortalamasıdır; manuel senaryo (18) skora ve pass rate'e girmez.
- Boş çalışma alanı tabanı en fazla 20 puandır (14, 15, 16: 20; 03: 5).
- Leaderboard satırı, kapsaması senaryo sayısının en az yarısı olan en yeni batch'ten alınır; kısmi koşu tam koşunun yerini almaz. Tarih hücresindeki (a/b) kapsamadır.
- Her senaryonun skoru run sayısı n üzerinden ortalanır. Ağırlığı w olan bir senaryonun tek run'ı 0'dan 100'e dönünce ağırlıklı skor 100·w/(n·W) puan oynar (W toplam ağırlık, şu an 45.5): w=2.5 için n=1'de yaklaşık 5.5, n=2'de 2.7 puan. Birkaç puanlık fark tek başına anlamlı sayılmamalıdır.

### Altyapı hataları
- Motor çökmesi (SIGABRT, GPU bellek hatası) ya da aynı token'ı tekrarlayan bozuk üretim saptanan run kaydedilmez; `--resume <batch>` ile yeniden koşulur.
- `protected_files` (meta.json) tanımlı senaryolarda başlangıç testleri doğrulamadan önce temiz kopyadan geri yazılır; değiştirilmişse `details` alanına not düşülür.
- Agent bubblewrap (`bwrap`) içinde çalışır; `cases/`, `results/`, `.cache/repos` ve `.git` boş görünür. Kapatmak için `BENCH_SANDBOX=0`.
- Ardışık 3 altyapı çökmesi olan run başarısız (0 puan) sayılır ve `infra_failed` işaretlenir; böylece sürekli çöken bir model zor senaryoları atlayarak avantaj sağlayamaz. Çökme, benchmark'ın ölçtüğü kullanılabilirliğin bir parçası olarak okunur (sebep GPU/ROCm olsa da); sayaçlar run klasöründeki `crashes.txt` içindedir.

### Harness
- Compaction `reserveTokens` 16384 tüm profillere sabittir: 32K pencerede eşik 16K, 64K pencerede 49K, 128K pencerede 114K. Farklı bağlam pencerelerindeki profiller bu yüzden doğrudan kıyaslanamaz.
- Compaction zamanlaması pi sürümüne bağlıdır. Her batch için `comparison.md` içindeki pi sürümünü kontrol edin; batch sırasında pi güncellenmemelidir.
- `run_bench.py`, `start_script` içinden `--max-context` veya `--ctx` bayrağını okur; bulunamazsa `profiles.json` içindeki `metadata.max_context` değerini kullanır ve bunu `BENCH_MAX_CONTEXT` olarak `setup.sh` betiğine aktarır.
- Profiller farklı örnekleme ve KV ayarlarıyla koşar; sonuçlar model ve ayar bütünüdür.
- 64K profiller maxTokens=8192, 128K profiller maxTokens=16384 ile koşar (önceki batch'lerde 4096 ve 16384 karışıktı; ablasyon: referans_sonuclar/ryzen5600_rx6700xt/KOSU-NOTLARI.md).
- Örnek profildeki port ile kendi `profiles.json` içindeki `base_url` aynı olmalıdır.

### Bilinen sınırlar
- 06: veri sabit olduğu için çıktı hardcode edilebilir.
- 08: sabit gizli anahtarın kaldırıldığı kontrol edilmez, yalnızca `compare_digest` kullanımı.
- 10: facade'ın gerçekten `BillingService`'e delege ettiği kontrol edilmez.
- 15: model dosyaları `grep` ile tararsa compaction hiç tetiklenmez (telemetrideki `compactions` değerine bakın). Ayrıca `BENCH_MAX_CONTEXT` yanlış geçilirse senaryo yanlış ölçekte kurulur.
- 17: yalnızca 15 madde; 19: 10 soru, 4 şık.

### Sanal ortam
- Sandbox içinde `.cache/venv` salt okunurdur; agent paket kuramaz ve ortak ortam batch boyunca değişmez. Paket listesi `configs/venv-freeze.txt` içinde saklanır.
- Case 01 ve 02 için çalışma alanındaki paketler ortamda kurulu değildir; komutlar `PYTHONPATH` ile çalışma alanı kodunu göstermelidir (promptlarda yazılıdır). PYTHONPATH gerekir.

## Kullanım
- Yeni batch: `NEW=1 fish scripts/gece.fish RUN_SAYISI` (yeni batch öncesi `cases`, `runner`, `configs` commitli olmalı).
- Mevcut batch'e devam: `fish scripts/gece.fish RUN_SAYISI BATCH_ADI` (`results/<batch>/commit.txt`, `maxtokens.json`, `maxTokens` eşitliği ve `git diff` kontrolü yapılır; bilerek atlamak için `FORCE=1`).
- Senaryo ve model filtresi: `CASES="..." MODELS="..."` ortam değişkenleri ile verilir.
- Manuel senaryo 18 puanları: `results/<batch>/<model>/18_voxel_pagoda_3d/run_N/manual_score.json`.
- Yayın: `fish scripts/yayinla.fish <batch>` (tabloları üretir, `referans_sonuclar/` altına kopyalar, commit ve push yapar).
- Duraklatma: `touch ~/.bench-duraklat` (mevcut run bitince bekler), `rm ~/.bench-duraklat` (devam). Hemen kesmek için `fish scripts/durdur.fish`; sonuçlar silinmez, `fish scripts/gece.fish 2 <batch>` ile devam edilir.

### Model eleme ve 128K
- `scripts/eleme.py`: `eleme` etiketli senaryolarla (03, 05, 07, 12, 13, 17, 19, 20, 21) skor, toplam süre, çıktı token sayısı ve model dosyası boyutunu Pareto ile karşılaştırır. Gürültü payı içinde başka bir model her eksende aynı ya da iyi, en az bir eksende belirgin iyiyse "ELENEBILIR" der.
- Batchler birleştirilir: her model ve senaryo için en yeni batchteki skor kullanılır. Profil adı düzenli ifadeyle dışarıda bırakılır: `HARIC="128k|harness" python scripts/eleme.py`.
- Hızlı eleme koşusu: `CASES=eleme MODELS="a b" fish scripts/gece.fish 1`.
- 128K profil: `.cache/venv/bin/python scripts/profil_ekle.py <kaynak_profil> <yeni_profil> 131072`, ardından `profiles.json` (`metadata`), `start_script` (`--ctx`) ve `configs/harness/models.json` (`id`, `contextWindow`, `maxTokens`) eşleşmesi doğrulanıp duman testi koşulur.
