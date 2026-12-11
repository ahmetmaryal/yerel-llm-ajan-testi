#!/usr/bin/env bash
set -euo pipefail

CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$CASE_DIR/workspace"
EXP="$CASE_DIR/expected"

rm -rf "$WS" "$EXP"
mkdir -p "$WS/tasks" "$WS/outputs" "$EXP"

cat << 'EOF_MD' > "$WS/INSTRUCTIONS.md"
# Türkçe Biçimbilim ve TDK İmla Görevi

Çalışma alanındaki `tasks/` klasöründe iki girdi dosyası bulunmaktadır:

1. **`tasks/morfoloji_gorevleri.jsonl`**:
   - `tur == "sentez"` olan satırlarda verilen `kok` ve `ekler` dizisini Türkçenin ses olaylarını (ünlü uyumu, ünlü düşmesi, ünlü daralması, ünsüz yumuşaması, ünsüz benzeşmesi, kaynaştırma ve kesme işareti kuralları) uygulayarak birleştir ve `outputs/morfoloji_sonuclari.jsonl` dosyasına `{"id": "...", "sonuc": "..."}` biçiminde yaz.
   - `tur == "cozumleme"` olan satırlarda verilen `sozcuk` için kök sözcüğü (`kok`), yapım eki içerip içermediğini (`yapim_eki_var_mi`: `true`/`false`) ve gerçekleşen ses olaylarını (`ses_olaylari` dizisi; izin verilen etiketler: `unlu_dusmesi`, `unlu_daralmasi`, `unsuz_yumusamasi`, `unsuz_benzesmesi`) belirle ve aynı JSONL dosyasına `{"id": "...", "kok": "...", "yapim_eki_var_mi": true, "ses_olaylari": [...]}` biçiminde yaz.

2. **`tasks/imla_ve_anlatim.md`**:
   - Metindeki tüm TDK imla, bağlaç/ek (`de/da`, `ki`), kısaltma eki ve birleşik sözcük yazım hatalarını düzelt.
   - Metnin anlamını, teknik terimlerini ve sayısal verilerini değiştirmeden yalnızca yazım hatalarını giderilmiş halini `outputs/duzeltilmis_metin.md` dosyasına kaydet.
EOF_MD

cat << 'EOF_JSONL' > "$WS/tasks/morfoloji_gorevleri.jsonl"
{"id": "S01", "tur": "sentez", "kok": "kitap", "ekler": ["-lar", "-ımız", "-da"]}
{"id": "S02", "tur": "sentez", "kok": "ağaç", "ekler": ["-ı", "-ndan"]}
{"id": "S03", "tur": "sentez", "kok": "burun", "ekler": ["-um"]}
{"id": "S04", "tur": "sentez", "kok": "git", "ekler": ["-iyor", "-um"]}
{"id": "S05", "tur": "sentez", "kok": "keskin", "ekler": ["-leş", "-tir", "-ici"]}
{"id": "S06", "tur": "sentez", "kok": "hukuk", "ekler": ["-u"]}
{"id": "S07", "tur": "sentez", "kok": "TÜBİTAK", "ekler": ["-ın"]}
{"id": "S08", "tur": "sentez", "kok": "2026", "ekler": ["-da"]}
{"id": "S09", "tur": "sentez", "kok": "söyle", "ekler": ["-yor"]}
{"id": "S10", "tur": "sentez", "kok": "seçim", "ekler": ["-de"]}
{"id": "C01", "tur": "cozumleme", "sozcuk": "gözlükçülerimizden"}
{"id": "C02", "tur": "cozumleme", "sozcuk": "kayıplarımız"}
{"id": "C03", "tur": "cozumleme", "sozcuk": "gönlümüzden"}
{"id": "C04", "tur": "cozumleme", "sozcuk": "bekliyorlar"}
{"id": "C05", "tur": "cozumleme", "sozcuk": "yurttaşlık"}
EOF_JSONL

cat << 'EOF_TXT' > "$WS/tasks/imla_ve_anlatim.md"
Kurumumuzun 14 Kasım 2026 tarihinde gerçekleştirdiği altyapı geçişinde herkez üzerine düşen görevi eksiksiz yerine getirdi. Ancak gece yarısı yapılan kontrollerde bir çok sunucuda bellek sızıntısı tespit edildi ve yedek küme de devre dışı kaldı. Sistem deki günlük kayıtları incelendiğinde hiç bir uyarı mesajının loglanmadığı görüldü.

Toplantıda ki teknik ekip bu hatanın yanlız tek bir yapılandırma dosyasından kaynaklandığını belirtti; fakat TDK'nin yayımladığı güncel terim kılavuzuna göre hazırlanan dokümantasyonda da eksiklikler vardı. Orda bulunan nöbetçi mühendisler sabah 06:15 itibarıyla herşeyi normale döndürdü.
EOF_TXT

cat << 'EOF_ANS' > "$EXP/answers.json"
{
  "morfoloji": {
    "S01": {"sonuc": "kitaplarımızda"},
    "S02": {"sonuc": "ağacından"},
    "S03": {"sonuc": "burnum"},
    "S04": {"sonuc": "gidiyorum"},
    "S05": {"sonuc": "keskinleştirici"},
    "S06": {"sonuc": "hukuku"},
    "S07": {"sonuc": "TÜBİTAK'ın"},
    "S08": {"sonuc": "2026'da"},
    "S09": {"sonuc": "söylüyor"},
    "S10": {"sonuc": "seçimde"},
    "C01": {"kok": "göz", "yapim_eki_var_mi": true, "ses_olaylari": ["unsuz_benzesmesi"]},
    "C02": {"kok": "kayıp", "yapim_eki_var_mi": false, "ses_olaylari": []},
    "C03": {"kok": "gönül", "yapim_eki_var_mi": false, "ses_olaylari": ["unlu_dusmesi"]},
    "C04": {"kok": "bekle", "yapim_eki_var_mi": false, "ses_olaylari": ["unlu_daralmasi"]},
    "C05": {"kok": "yurt", "yapim_eki_var_mi": true, "ses_olaylari": ["unsuz_benzesmesi"]}
  },
  "imla_korunacak": ["kurumumuzun", "gerçekleştirdiği", "altyapı geçişinde", "eksiksiz yerine getirdi", "bellek sızıntısı", "tespit edildi", "devre dışı kaldı", "günlük kayıtları", "uyarı mesajının", "loglanmadığı", "teknik ekip", "yapılandırma dosyasından", "yayımladığı", "güncel terim kılavuzuna", "dokümantasyonda", "eksiklikler", "nöbetçi mühendisler", "itibarıyla", "normale döndürdü"],
  "imla_zorunlu": [
    "herkes",
    "birçok",
    "yedek küme de",
    "Sistemdeki",
    "hiçbir",
    "Toplantıdaki",
    "yalnız",
    "TDK'nın",
    "Orada",
    "her şeyi",
    "14 Kasım 2026",
    "06:15"
  ],
  "imla_yasakli": [
    "herkez",
    "bir çok",
    "Sistem deki",
    "hiç bir",
    "Toplantıda ki",
    "yanlız",
    "TDK'nin",
    "Orda",
    "herşey"
  ]
}
EOF_ANS
