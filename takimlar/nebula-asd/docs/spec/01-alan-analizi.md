# 01 — Projenin YZ alanı

## Kısa cevap

Proje **bilgisayarlı görü değildir**. **Sinyal işleme destekli, zaman serisi üzerinde makine
öğrenmesi ve derin öğrenme** projesidir. Uygulama alanı olarak **titreşim tabanlı arıza teşhisi
(kestirimci bakım / prognostics & health management)**'dir. Şartnamedeki örnek alanlardan
"IMU verisinden anomali tespiti"ne doğrudan denk gelir.

## Katman katman

| Katman | Alan | Projedeki karşılığı |
|---|---|---|
| Ön işleme | **Sayısal sinyal işleme (DSP)** | Pencereleme, FFT, log-genlik spektrumu, PWM'e göre normalize etme |
| Temel model | **Klasik makine öğrenmesi** | Elle çıkarılmış spektral öznitelikler + karar ağacı |
| Ana model | **Derin öğrenme** | 1D CNN (zaman serisi ya da spektrum girişli), INT8, TIDL'de |
| Karar katmanı | Kural tabanlı zamansal filtre | "N pencereden M'si aynı sonucu verirse uyar" |

## "Anomali tespiti" mi, "sınıflandırma" mı?

Planınızdaki veri toplama (sağlam / bantlı / çentikli / eğri, her motor için ayrı) **etiketli
arıza verisi** üretiyor. Bu, teknik olarak **denetimli çok sınıflı sınıflandırma (arıza teşhisi)**dır:
model hem *hangi motor* hem *hangi arıza* sorusuna cevap verir.

Gerçek anlamda "anomali tespiti" ise yalnızca sağlam veriyle eğitilip normalden sapmayı yakalayan
yöntemlerdir (otokodlayıcı, one-class). Önerimiz:

- **Ana iddia:** "Derin öğrenme tabanlı, IMU titreşiminden motor/pervane arıza sınıflandırması."
- **Bonus (Final'e):** Sağlam veriyle eğitilmiş küçük bir otokodlayıcıyla "bilinmeyen arıza" skoru.
  Eğitimde hiç görülmemiş bir arıza türüne karşı da uyarı vermesi jüriye güçlü bir hikâye.

### Güncelleme (2026-12-19, K-14)

Uçuş verisi, mutlak değerlere bakan bir sınıflandırıcının yeni bir drone'a taşınmadığını gösterdi
(Drone A → Drone_B: 5 sınıf %43, sağlıklı uçuşun tamamı "arızalı"). Hedef **bakımda motor ve pervane sağlık
kontrolü** olarak netleşti ve iki katmana ayrıldı:

- **Anomali tespiti (asıl iddia):** drone'un kendi orijinine (sağlıklı kabul edilen başlangıç) göre sapma
  skoru. Eğitim gerektirmez, her drone'a taşınır, görülmemiş arızayı da yakalar.
- **Teşhis (denetimli sınıflandırma):** sapma vektöründen hangi motor ve hangi arıza; 1D CNN (TIDL) burada.

## Jüri açısından neden önemli

- Şartname "model eğitmek puan kazandırır" ve "hızlandırıcı kullanımı değerlendirilir" diyor.
  Karar ağacı TIDL'de çalışmaz (CPU'da kalır); **ana model 1D CNN olmalı ve TIDL'de koşmalı.**
  Karar ağacı karşılaştırma tabanı (baseline) olarak kalır.
- README'de "FFT CPU'da, CNN katmanları TIDL'de, softmax/argmax CPU'da" gibi net bir dağılım yazılır.
- CPU vs TIDL doğruluk ve gecikme karşılaştırması README "Sonuçlar" tablosuna girer.
