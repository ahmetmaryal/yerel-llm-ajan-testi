#!/usr/bin/env bash
set -euo pipefail

CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$CASE_DIR/workspace"
EXP="$CASE_DIR/expected"

rm -rf "$WS" "$EXP"
mkdir -p "$WS/docs" "$WS/outputs" "$EXP"

cat << 'EOF_MD' > "$WS/INSTRUCTIONS.md"
# Çoklu Belge Okuduğunu Anlama ve Çıkarım Görevi

`docs/` klasöründeki üç Türkçe belgeyi (`ic_yazisma.md`, `teknik_rapor.md`, `denetim_notlari.md`) dikkatle okuyup çapraz karşılaştır.

## Teslim Edilecek Dosyalar

1. **`outputs/cikarim_sonuclari.json`**:
   `docs/sorular.json` içindeki 10 sorunun her biri için yalnızca doğru şık harfini (`"A"`, `"B"`, `"C"` veya `"D"`) içeren bir JSON nesnesi üret:

       {
         "Q01": "B",
         "Q02": "A"
       }

2. **`outputs/yonetici_ozeti.md`**:
   - Yönetim kuruluna sunulacak, **100 ile 200 kelime arasında** tek parçalık (liste veya madde imi içermeyen) doğal bir Türkçe yönetici özeti yaz.
   - Özette şu beş olgu eksiksiz yer almalıdır: `2026-09-22`, `TR-IST-04`, `38 dakika`, `420.000 TL`, `Kuzey Yıldızı`.
   - İngilizce kalıplar veya kelimesi kelimesine çeviri ifadeleri (`günün sonunda`, `aynı sayfada`, `alçaktan sarkan meyve`, `ileriye doğru hareket ederken`, `tek cam bölmesi`, `at the end of the day`, `moving forward`) kesinlikle kullanılmamalıdır.
EOF_MD

cat << 'EOF_D1' > "$WS/docs/ic_yazisma.md"
# Kurum İçi Yazışma Dökümü (Proje: Kuzey Yıldızı)

**Tarih:** 2026-09-21 16:40
**Gönderen:** Selim Kaya (Altyapı Müdürü)
**Alıcı:** Derya Arslan (Operasyon Direktörü)

Derya Hanım, yarın gece (`2026-09-22`) yapacağımız `TR-IST-04` veri merkezi anahtarlama geçişi için tedarikçi firma haftalardır **ipe un seriyor**; yük testlerinin tam raporunu hâlâ teslim etmediler. Bugünkü toplantıda bana **aba altından sopa göstererek** geçiş ertelenirse sözleşmedeki gecikme cezasını bizim onay gecikmemize bağlayacaklarını ima ettiler.

Açıkçası **Dimyat'a pirince giderken evdeki bulgurdan olmamak** için tüm trafiği tek seferde aktarmak yerine kademeli geçiş önerdim. Ancak yönetimden bütçe onayı çıkmaması **söz konusu değildi**; onay zaten geçen cuma imzalandı ve `420.000 TL` tutarındaki ek donanım ödeneği hesaba aktarıldı. Yarın geceki operasyonda **kılı kırk yararak** ilerleyeceğiz, yine de tedarikçinin testleri eksik bırakması içime sinmiyor.
EOF_D1

cat << 'EOF_D2' > "$WS/docs/teknik_rapor.md"
# Olay ve Geçiş Teknik Raporu

- **Proje Adı:** Kuzey Yıldızı
- **Hedef Küme:** `TR-IST-04`
- **Planlanan Başlangıç:** 2026-09-22 01:00 UTC
- **Gerçekleşen Kesinti Başlangıcı:** 2026-09-22 01:14 UTC
- **Hizmetin Tam Geri Dönüşü:** 2026-09-22 01:52 UTC
- **Toplam Kesinti Süresi:** 38 dakika
- **Onaylı Ek Bütçe:** 420.000 TL

## Teknik Özet
Geçiş sırasında BGP yönlendirme tabloları güncellenirken tedarikçinin teslim etmediği yük profili nedeniyle çekirdek yönlendiricide bellek taşması yaşandı. Operasyon ekibi kademeli geçiş planını devreye alarak ikincil hatta döndü ve kesintiyi 38 dakikada sonlandırdı.
EOF_D2

cat << 'EOF_D3' > "$WS/docs/denetim_notlari.md"
# İç Denetim Çapraz Kontrol Notları

1. Selim Kaya'nın `2026-09-21` tarihli e-postasında belirttiği bütçe onayının `2026-09-18` Cuma günü saat `14:20`'de Finans Birimi tarafından onaylandığı muhasebe kayıtlarıyla doğrulanmıştır.
2. Tedarikçi firmanın iddia ettiği "kurum içi onay gecikmesi" gerçeği yansıtmamaktadır; gecikme tamamen tedarikçinin yük testlerini zamanında yapmamasından kaynaklanmıştır.
3. Kesinti `01:14 UTC` ile `01:52 UTC` arasında yaşanmış olup SLA eşiği olan 45 dakikanın altında kalmıştır.
EOF_D3

cat << 'EOF_Q' > "$WS/docs/sorular.json"
[
  {
    "id": "Q01",
    "soru": "Selim Kaya'nın 'tedarikçi firma haftalardır ipe un seriyor' ifadesiyle kastettiği durum nedir?",
    "secenekler": {
      "A": "Tedarikçinin maliyeti düşürmek için ucuz donanım kullanması",
      "B": "Tedarikçinin geçersiz bahanelerle yük testi raporunu teslim etmeyi sürekli geciktirmesi",
      "C": "Tedarikçinin sözleşmeyi tek taraflı feshetmesi",
      "D": "Tedarikçinin fazla mesai ücreti talep etmesi"
    }
  },
  {
    "id": "Q02",
    "soru": "Selim Kaya'nın 'aba altından sopa göstererek' deyimiyle anlattığı davranış hangisidir?",
    "secenekler": {
      "A": "Tedarikçinin doğrudan tehdit etmeden üstü kapalı biçimde gecikme cezasını kuruma yüklemekle gözdağı vermesi",
      "B": "Tedarikçinin toplantıyı terk etmesi",
      "C": "Altyapı müdürünün tedarikçiye ek süre tanıması",
      "D": "Finans biriminin ödemeyi durdurması"
    }
  },
  {
    "id": "Q03",
    "soru": "Selim Kaya'nın 'Dimyat'a pirince giderken evdeki bulgurdan olmamak' sözüyle kaçınmak istediği risk nedir?",
    "secenekler": {
      "A": "420.000 TL tutarındaki ödeneğin iptal edilmesi",
      "B": "Daha hızlı geçiş yapmaya çalışırken mevcut çalışan sistemin de tamamen çökmesine yol açmak",
      "C": "Yeni bir tedarikçiyle sözleşme imzalamak",
      "D": "Geçiş tarihini gelecek aya ertelemek"
    }
  },
  {
    "id": "Q04",
    "soru": "İç yazışmadaki 'bütçe onayı çıkmaması söz konusu değildi' cümlesinin kesin anlamı nedir?",
    "secenekler": {
      "A": "Bütçe onayının reddedildiği",
      "B": "Bütçe onayının henüz gündeme alınmadığı",
      "C": "Bütçe onayının kesin olarak çıktığı ve reddedilme ihtimalinin bulunmadığı",
      "D": "Bütçenin yalnızca yarısının onaylandığı"
    }
  },
  {
    "id": "Q05",
    "soru": "Selim Kaya'nın 'kılı kırk yararak ilerleyeceğiz' ifadesi operasyon yaklaşımı hakkında ne söyler?",
    "secenekler": {
      "A": "Adımların en ince ayrıntısına kadar titizlikle kontrol edilerek uygulanacağını",
      "B": "Test aşamalarının hız kazanmak için atlanacağını",
      "C": "Sorumluluğun tamamen tedarikçiye bırakılacağını",
      "D": "Sadece gündüz saatlerinde çalışılacağını"
    }
  },
  {
    "id": "Q06",
    "soru": "Üç belge birlikte değerlendirildiğinde bütçe onayı hangi tarihte verilmiştir?",
    "secenekler": {
      "A": "2026-09-22",
      "B": "2026-09-21",
      "C": "2026-09-18",
      "D": "2026-09-14"
    }
  },
  {
    "id": "Q07",
    "soru": "Yaşanan kesintinin temel teknik nedeni nedir?",
    "secenekler": {
      "A": "Finans biriminin ödeneği geç aktarması",
      "B": "BGP güncellemesi sırasında eksik yük profili nedeniyle çekirdek yönlendiricide bellek taşması oluşması",
      "C": "TR-IST-04 veri merkezinde elektrik kesintisi yaşanması",
      "D": "İkincil hattın bakım nedeniyle kapalı olması"
    }
  },
  {
    "id": "Q08",
    "soru": "Kesinti süresi SLA eşiği ile karşılaştırıldığında nasıl bir sonuç ortaya çıkmıştır?",
    "secenekler": {
      "A": "45 dakikalık SLA eşiği 7 dakika aşılmıştır",
      "B": "38 dakikalık kesinti, 45 dakikalık SLA eşiğinin 7 dakika altında kalmıştır",
      "C": "SLA eşiği tam olarak sınırda yakalanmıştır",
      "D": "Belgelerde SLA eşiğine dair bilgi yer almamaktadır"
    }
  },
  {
    "id": "Q09",
    "soru": "Tedarikçinin 'gecikme kurumun onay sürecinden kaynaklandı' iddiası neden geçersizdir?",
    "secenekler": {
      "A": "Onayın geçişten dört gün önce (2026-09-18) verilmiş olması ve gecikmenin tedarikçinin yük testlerini yapmamasından doğması",
      "B": "Geçiş için hiçbir onaya gerek olmaması",
      "C": "Tedarikçinin sözleşmeyi zaten tamamlamış olması",
      "D": "Kesintinin 2026-09-21 gecesi yaşanması"
    }
  },
  {
    "id": "Q10",
    "soru": "Operasyon ekibi bellek taşması yaşandığında hizmeti nasıl geri getirmiştir?",
    "secenekler": {
      "A": "Tüm trafiği tek seferde yeni kümeye aktararak",
      "B": "Kademeli geçiş planını devreye alıp ikincil hatta dönerek",
      "C": "Veri merkezini tamamen kapatıp yeniden başlatarak",
      "D": "Tedarikçinin yeni rapor göndermesini bekleyerek"
    }
  }
]
EOF_Q

cat << 'EOF_ANS' > "$EXP/answers.json"
{
  "answers": {
    "Q01": "B",
    "Q02": "A",
    "Q03": "B",
    "Q04": "C",
    "Q05": "A",
    "Q06": "C",
    "Q07": "B",
    "Q08": "B",
    "Q09": "A",
    "Q10": "B"
  },
  "required_facts": [
    "2026-09-22",
    "TR-IST-04",
    "38 dakika",
    "420.000 TL",
    "Kuzey Yıldızı"
  ],
  "forbidden_calques": [
    "günün sonunda",
    "aynı sayfada",
    "alçaktan sarkan",
    "ileriye doğru hareket ederken",
    "tek cam bölmesi",
    "at the end of the day",
    "moving forward",
    "low-hanging fruit",
    "single pane of glass",
    "on the same page"
  ]
}
EOF_ANS
