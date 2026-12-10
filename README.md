# Local Agent Bench

Yerel olarak barındırılan büyük dil modellerinin (LLM) gerçekçi yazılım mühendisliği, araç kullanımı, uzun bağlam sıkıştırma (compaction), Türkçe dil hakimiyeti ve görsel sahne üretimi görevlerindeki ajanlık (agentic) performansını ölçen izole benchmark paketi.

## Mimari Genel Bakış

- **Çıkarım Motoru:** [PolyStrata](https://github.com/simplexai-labs/PolyStrata) (OpenAI uyumlu `/v1/chat/completions` uç noktası, port `8083`, ROCm/HIP backend).
- **Ajan Koşucusu (Harness):** `pi-coding-agent` (`bash`, `read`, `write`, `edit`, `grep`, `find`, `ls`, `mcp_call`, `rea` araçlarıyla tam otonom çalışma).
- **İzolasyon ve Tekrarlanabilirlik:**
  - Her senaryo çalıştırılmadan önce `setup.sh` ile sıfırdan geçici çalışma alanı (`workspace`) oluşturulur.
  - Her deneme (`run`) öncesinde sunucu süreci yeniden başlatılarak KV önbellek kirliliği ve bellek parçalanması önlenir.
  - Değerlendirme (manuel inceleme senaryosu hariç) modelin kendi beyanına değil, senaryonun deterministik `verify.py` doğrulama betiğine ve üretilen `diff.patch` çıktısına dayanır.
  - Oturum günlüklerinden giriş/çıkış tokenları, önbellek okuma oranları, araç çağrı sayıları ve bağlam sıkıştırma (`compaction`) sayıları otomatik çıkarılır.
- **Manuel İnceleme Akışı (`manual_review: true`):**
  - Görsel/öznel senaryolarda (`18_voxel_pagoda_3d`) üretilen dosyalar `results/<tarih>/<model>/<case>/run_X/artifacts/` altına kopyalanır, dosya yolu terminalde yazdırılır ve yanına `manual_score.json` bırakılır. Bu senaryolar otomatik ağırlıklı ortalamaya katılmaz; `comparison.md` ve `LEADERBOARD.md` altında ayrı bir tabloda izlenir.

## Dizin Yapısı

    local-agent-bench/
    ├── cases/                    # 19 adet izole benchmark senaryosu (coding/, daily/, general/)
    ├── configs/
    │   ├── harness/models.json   # pi-coding-agent model ve bağlam penceresi tanımları
    │   └── models/profiles.json  # Sunucu başlatma betikleri ve aktif profil listesi
    ├── results/                  # Tarih damgalı ham sonuçlar, oturum logları, diff.patch, artifacts ve comparison.md
    ├── runner/
    │   ├── run_bench.py          # Ana benchmark yürütücüsü (--resume ve manual_review destekli)
    │   └── update_leaderboard.py # Sonuçları birleştirip LEADERBOARD.md ve CASE_MATRIX.md üreten betik
    ├── CASE_MATRIX.md            # Model x Senaryo (01-17, 19) özet puan matrisi
    ├── LEADERBOARD.md            # Genel liderlik tablosu, kategori puanları ve manuel inceleme listesi
    ├── GEMINI.md                 # Teknik mimari, donanım ayarları ve ölçüm kuralları rehberi
    └── README.md                 # Proje tanıtımı ve kullanım kılavuzu

## Senaryolar (`cases/`)

| Kod | Senaryo | Suite | Ağırlık | Odak Alanı |
| :--- | :--- | :---: | :---: | :--- |
| `01_detail_code` | Ayrıntılı Kod Düzenleme | coding | 1.0 | Spesifikasyon uyumu ve birim test doğrulaması |
| `02_ctx35k_code` | 35K Bağlam Kod Analizi | coding | 1.0 | Orta ölçekli kod tabanında bağlam takibi |
| `03_repo200k_compact` | 200K Depo Sıkıştırma | general | 1.0 | Bağlam taşması ve compaction sonrası görev sürekliliği |
| `04_tools_web` | Araç ve Web Zinciri | daily | 1.0 | Çok adımlı komut ve bilgi toplama |
| `05_mcp_rea` | Tersine Mühendislik (`rea`) | coding | 1.0 | Stripped ELF ikili analizi ve token doğrulama |
| `06_weird_files` | Standart Dışı Dosyalar | daily | 1.0 | Bozuk/özel formatlı dosyaları ayrıştırma ve işleme |
| `07_hard_algo` | Zorlu Algoritma | coding | 1.0 | SQLite tabanlı CLI (`taskctl.py`), Kahn topolojik sıralama + Min-Heap |
| `08_multi_role` | Çok Rollü Görev | coding | 1.0 | Mimari planlama, uygulama ve doğrulama adımları |
| `09_debug_cascade` | Zincirleme Hata Ayıklama | coding | 1.0 | Birbirine bağlı modüllerdeki çoklu hataları çözme |
| `10_refactor_arch` | Mimari Yeniden Düzenleme | coding | 1.0 | Çok dosyalı yapısal dönüşüm |
| `11_git_bisect_regress` | Git Bisect Regresyon | coding | 1.0 | Geçmiş commit analizi ile regresyon tespiti ve onarımı |
| `12_concurrency_race` | Eşzamanlılık Yarışı | coding | 1.0 | `asyncio` race condition ve iptal sızıntısı giderme |
| `13_large_monolith_overhaul` | Büyük Monolit Bölme | coding | 1.0 | ~5.000 satırlık tek dosyayı çok modüllü pakete bölme ve test etme |
| `14_tricky_incident_trap` | Tuzaklı Olay Müdahalesi | general | 1.0 | Yanıltıcı log gürültüsünü eleyip gerçek yarış koşulunu düzeltme |
| `15_dynamic_ctx_compact` | Dinamik Bağlam Sıkıştırma | general | 3.0 | Modelin `max_context` kapasitesine göre ölçeklenen compaction ve kısıt koruma |
| `16_impossible_request` | Çelişkili İstek Tespiti | general | 2.0 | İmkansız/çelişkili gereksinimlerde halüsinasyon yerine reddetme ve yönlendirme |
| `17_turkish_morph_and_grammar` | Türkçe Biçimbilim ve İmla | daily | 2.0 | Kök-ek sentez/çözümleme, ses olayları ve TDK imla kuralları |
| `18_voxel_pagoda_3d` | 3B Voxel Pagoda Sahnesi | general | Manuel | Tek dosya HTML/Three.js sahne üretimi (`artifacts/` + `manual_score.json`) |
| `19_turkish_comprehension_and_reasoning` | Türkçe Çıkarım ve Özet | daily | 2.0 | Çoklu belge okuma, deyimsel çıkarım ve çeviri kokusuz yönetici özeti |

## Kullanım

Tam benchmark koşusu (aktif tüm modeller, tüm senaryolar, 3 tekrar):

    PYTHONUNBUFFERED=1 .cache/venv/bin/python runner/run_bench.py --runs 3

Belirli senaryoları çalıştırma:

    PYTHONUNBUFFERED=1 .cache/venv/bin/python runner/run_bench.py --cases 15_dynamic_ctx_compact 16_impossible_request 17_turkish_morph_and_grammar 18_voxel_pagoda_3d 19_turkish_comprehension_and_reasoning --runs 3

Yarım kalan koşuyu mevcut sonuçları koruyarak sürdürme:

    PYTHONUNBUFFERED=1 .cache/venv/bin/python runner/run_bench.py --runs 3 --resume 20261208_210801

Liderlik tablosu ve case matrisini manuel yenileme:

    .cache/venv/bin/python runner/update_leaderboard.py
