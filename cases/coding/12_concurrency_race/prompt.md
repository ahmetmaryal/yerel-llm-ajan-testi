`scheduler/pool.py` icindeki `AsyncBatchDispatcher` sinifi ayni anda gelen istekleri gruplayip isliyor ve sonuc bekleyen cagiranlara (caller) dagitiyor. Ancak yuksek eszamanlilik altinda ve iptal (`asyncio.CancelledError`) durumlarinda su uc hata olusuyor:

1. Ayni anahtarla (`key`) eszamanli gelen iki istek yaris durumuna (race condition) girip isi iki kez calistiriyor veya ikinci cagiran sonsuza dek asili kaliyor (deadlock).
2. Cagiranlardan biri zaman asimiyla (`asyncio.wait_for`) iptal edildiginde, ayni anahtari bekleyen diger cagiranlar da kiriliyor ya da arka planda tamamlanmamis (pending) gorev sizintisi kaliyor.
3. `shutdown()` cagrildiktan sonra yeni istekler duzgun hata (`RuntimeError`) dondurmuyor veya mevcut ucus halindeki (in-flight) isler temiz kapanmiyor.

`scheduler/pool.py` dosyasini duzelt ve `pytest` altindaki tum eszamanlilik stres testlerini gecir.
