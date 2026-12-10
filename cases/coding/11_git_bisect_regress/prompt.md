Bu depoda fatura ve indirim hesaplama kutuphanesi (`billing/`) yer aliyor. Son yapilan refactor ve ozellik eklemelerinden sonra `pytest` icindeki `test_tiered_coupon_cap` testi kirildi, ancak onceki commitlerde bu test geciyordu.

Gorevin:
1. `git log`, `git diff` veya `git bisect` kullanarak regresyonun hangi commit'te ve hangi mantiksal varsayimla olustugunu tespit et.
2. Onceki commitlerde eklenen yeni ozellikleri (vergi yuvarlama, coklu para birimi kuru ve sadakat puani kurallari) bozmadan regresyonu duzelt.
3. Tum `pytest` test paketinin hatasiz gectigini dogrula.
