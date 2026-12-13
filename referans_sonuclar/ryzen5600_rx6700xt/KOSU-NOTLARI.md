# Koşu Notları (2026-12-13)

- Batch 20261213_070205, kod commit 9df7cc7, pi 1.9.1, Ryzen 5 5600 ve RX 6700 XT, PolyStrata.
- groot-64k, groot-q4km-64k, inkling2mini-gsq-rco-iq3s-64k ve gemma4-q4kxl-64k ilk turda (07:02-12:23), inkling2mini-ud-iq4xs-64k aynı batche sonradan eklendi (15:08-16:38).
- Her model ve senaryo için tek run (n=1).
- Altyapı: ud için ilk turda 3 motor çökmesi (01, 02, 12) kaydedilmeden yeniden koşuldu; diğer modellerde çökme olmadı.
- maxTokens: gemma, groot ve groot-q4km 4096; inkling2mini profilleri 16384. Kesilen cevaplar için bu dizindeki notlara bakın; senaryo 18 manuel puanları bu sınırdan etkilenmiş olabilir.
- Manuel senaryo 18 puanları elle verilmiştir ve ağırlıklı skora girmez.

## Ablasyon: maxTokens 4096 ve 16384 (batch 20261213_164632, n=1)

| Model | Senaryo | 4096 | 16384 |
| :--- | :--- | :---: | :---: |
| gemma4-q4kxl-64k | 07_hard_algo | 50 | 100 |
| gemma4-q4kxl-64k | 12_concurrency_race | 0 | 0 |
| gemma4-q4kxl-64k | 13_large_monolith_overhaul | 75 | 46 |
| gemma4-q4kxl-64k | 14_tricky_incident_trap | 100 | 90 |
| groot-64k | 07_hard_algo | 100 | 100 |
| groot-64k | 12_concurrency_race | 100 | 100 |
| groot-64k | 13_large_monolith_overhaul | 100 | 100 |
| groot-64k | 14_tricky_incident_trap | 100 | 30 |
| groot-q4km-64k | 07_hard_algo | 100 | 100 |
| groot-q4km-64k | 12_concurrency_race | 100 | 100 |
| groot-q4km-64k | 13_large_monolith_overhaul | 100 | 100 |
| groot-q4km-64k | 14_tricky_incident_trap | 100 | 100 |

Sonuc: sistematik bir iyilesme yok (gemma 07 +50, 13 -29, 14 -10; groot 14 -70; groot-q4km degismedi). Ayni yapilandirmada tek run farki agirlikli skoru 4 puandan fazla oynatabilir (groot 14: 100 ve 30, yani -4.4 puan). Bu yuzden n=1 skorlari arasindaki 4-5 puanlik farklar guvenilir degildir.
