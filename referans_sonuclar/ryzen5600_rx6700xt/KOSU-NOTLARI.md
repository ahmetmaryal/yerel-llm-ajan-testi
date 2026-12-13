# Koşu Notları (2026-12-13)

- Batch 20261213_070205, kod commit 9df7cc7, pi 1.9.1, Ryzen 5 5600 ve RX 6700 XT, PolyStrata.
- groot-64k, groot-q4km-64k, inkling2mini-gsq-rco-iq3s-64k ve gemma4-q4kxl-64k ilk turda (07:02-12:23), inkling2mini-ud-iq4xs-64k aynı batche sonradan eklendi (15:08-16:38).
- Her model ve senaryo için tek run (n=1).
- Altyapı: ud için ilk turda 3 motor çökmesi (01, 02, 12) kaydedilmeden yeniden koşuldu; diğer modellerde çökme olmadı.
- maxTokens: gemma, groot ve groot-q4km 4096; inkling2mini profilleri 16384. Kesilen cevaplar için bu dizindeki notlara bakın; senaryo 18 manuel puanları bu sınırdan etkilenmiş olabilir.
- Manuel senaryo 18 puanları elle verilmiştir ve ağırlıklı skora girmez.
