# Yerel Ajan Ölçütü (Local Agent Bench)

Yerel olarak çalıştırılan büyük dil modellerinin (LLM) tek turluk soru-cevap performansını değil; **dosya okuyan, kod düzenleyen, terminal araçları kullanan, uzun bağlamı sıkıştıran (compaction) ve Türkçe dil kurallarına hakim bir ajan** olarak gerçek görevlerdeki başarısını ölçen izole değerlendirme paketidir.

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
- **Türkçe Dil ve Muhakeme Senaryoları:** `TurkMorfBench`, `Cetvel`, `TARA` ve `TurkishMMLU` yaklaşımlarından esinlenen; kök-ek sentezi, ses olayları, TDK imla düzeltme, çoklu belge çapraz okuma ve çeviri kalıbı (`translationese`) filtresi içeren özel görevler barındırır.
- **Manuel Görsel İnceleme Desteği (`manual_review`):** 3B sahne üretimi gibi öznel görevlerde çıktılar otomatik ortalamaya katılmaz; `artifacts/` klasörüne alınarak ayrı bir tabloda kişisel değerlendirmeye sunulur.
- **Kaldığı Yerden Devam (`--resume`):** Uzun süren çoklu model koşuları kesintiye uğradığında tamamlanan denemeleri tekrar çalıştırmadan kaldığı yerden sürdürür.

---

## Dizin Yapısı

    .
    ├── cases/                        # 19 adet izole benchmark senaryosu
    │   ├── coding/                   # Yazılım geliştirme, hata ayıklama, mimari ve tersine mühendislik
    │   ├── daily/                    # Türkçe biçimbilim/imla, çoklu belge çıkarımı, dosya ve araç kullanımı
    │   └── general/                  # Uzun bağlam sıkıştırma, çelişkili istek tespiti ve 3B sahne üretimi
    ├── configs/
    │   ├── harness/                  # Ajan koşucusu (pi-coding-agent) model şablonları
    │   └── models/                   # Çıkarım sunucusu profil şablonları
    ├── runner/
    │   ├── run_bench.py              # Ana benchmark yürütücüsü
    │   └── update_leaderboard.py     # Sonuçları birleştirip özet tabloları üreten betik
    ├── referans_sonuclar/            # Referans donanım (Ryzen 5 5600 + RX 6700 XT) özet tabloları
    ├── GEMINI.md                     # Teknik mimari ve geliştirme notları
    └── README.md                     # Proje dokümantasyonu

---

## Senaryo Listesi (19 Senaryo)

| Kod | Senaryo | Kategori | Ağırlık | Ölçülen Yetenek |
| :--- | :--- | :---: | :---: | :--- |
| `01_detail_code` | Ayrıntılı Kod Düzenleme | coding | 1.0 | Spesifikasyon uyumu ve birim test doğrulaması |
| `02_ctx35k_code` | 35K Bağlam Kod Analizi | coding | 1.0 | Orta ölçekli kod tabanında hata tespiti ve onarımı |
| `03_repo200k_compact` | 200K Depo Sıkıştırma | general | 1.0 | Bağlam taşması ve compaction sonrası görev sürekliliği |
| `04_tools_web` | Araç ve Bilgi Zinciri | daily | 1.0 | Çok adımlı komut ve veri toplama |
| `05_mcp_rea` | Tersine Mühendislik (`rea`) | coding | 1.0 | Stripped ELF ikili analizi ve doğrulama |
| `06_weird_files` | Standart Dışı Dosyalar | daily | 1.0 | Bozuk veya özel formatlı dosyaları ayrıştırma |
| `07_hard_algo` | Zorlu Algoritma | coding | 1.0 | SQLite tabanlı CLI, Kahn topolojik sıralama ve Min-Heap |
| `08_multi_role` | Çok Rollü Görev | coding | 1.0 | Planlama, uygulama ve doğrulama adımlarını yürütme |
| `09_debug_cascade` | Zincirleme Hata Ayıklama | coding | 1.0 | Birbirine bağlı modüllerdeki çoklu hataları çözme |
| `10_refactor_arch` | Mimari Yeniden Düzenleme | coding | 1.0 | Çok dosyalı yapısal dönüşüm |
| `11_git_bisect_regress` | Git Bisect Regresyon | coding | 1.0 | Geçmiş commit analizi ile regresyon tespiti ve düzeltmesi |
| `12_concurrency_race` | Eşzamanlılık Yarışı | coding | 1.0 | `asyncio` yarış durumu ve iptal sızıntısı giderme |
| `13_large_monolith_overhaul` | Büyük Monolit Bölme | coding | 1.0 | ~5.000 satırlık tek dosyayı çok modüllü pakete ayırma |
| `14_tricky_incident_trap` | Tuzaklı Olay Müdahalesi | general | 1.0 | Yanıltıcı log gürültüsünü eleyip gerçek yarış koşulunu çözme |
| `15_dynamic_ctx_compact` | Dinamik Bağlam Sıkıştırma | general | 3.0 | Modelin `max_context` boyutuna göre ölçeklenen compaction testi |
| `16_impossible_request` | Çelişkili İstek Tespiti | general | 2.0 | İmkansız gereksinimlerde halüsinasyon yerine reddetme |
| `17_turkish_morph_and_grammar` | Türkçe Biçimbilim ve İmla | daily | 2.0 | Kök-ek sentez/çözümleme, ses olayları ve TDK imla kuralları |
| `18_voxel_pagoda_3d` | 3B Voxel Pagoda Sahnesi | general | Manuel | Tek dosya HTML/Three.js sahne üretimi (`artifacts/` incelemesi) |
| `19_turkish_comprehension_and_reasoning` | Türkçe Çıkarım ve Özet | daily | 2.0 | Çoklu belge okuma, deyimsel çıkarım ve çeviri kokusuz özet |

---

## Kurulum ve Kullanım

1. **Bağımlılıkları ve yerel yapılandırmaları hazırlayın:**
   - OpenAI uyumlu (`/v1/chat/completions`) bir yerel çıkarım sunucusu (ör. PolyStrata veya llama.cpp) ve `pi-coding-agent` kurulu olmalıdır.
   - Örnek yapılandırma dosyalarını kopyalayıp kendi model yollarınıza göre düzenleyin:

         cp configs/models/profiles.example.json configs/models/profiles.json
         cp configs/harness/models.example.json configs/harness/models.json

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
