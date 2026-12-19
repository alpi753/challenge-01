# 02 — Gereksinimler

Öncelik: **MVP** = 20 Aralık teslimi için şart. **Final** = finalist olunursa 21 Ocak'a kadar.
Durum: ☐ açık, ◐ sürüyor, ☑ doğrulandı.

## Yarışma uyumu

| Kimlik | Gereksinim | Kabul ölçütü | Öncelik | Durum |
|---|---|---|---|---|
| G-01 | Takım klasörü şablona uygun | `python3 olcum/kontrol.py --takim nebula-asd` 0 hata | MVP | ◐ 0 hata (19 Ara 18.30); 32 uyarı README/LICENSE yer tutucuları (T-12) |
| G-02 | Kartta uçtan uca değerlendirme | `sudo python3 olcum/calistir.py --takim nebula-asd` → `basarili` | MVP | ☐ |
| G-03 | Çıkarım tamamen O1'de, internetsiz | `degerlendir.sh` internetsiz modda geçer | MVP | ☐ |
| G-04 | Model TIDL hızlandırıcısında çalışır | ONNX Runtime `TIDLExecutionProvider` ile çalışıyor; README'de katman dağılımı | MVP | ☐ |
| G-05 | `test-seti/` eğitimde kullanılmamış uçuş/kayıtlardan | Ayrım listesi `training/` altında; README'de açıklama | MVP | ◐ `training/kayitlar.csv` + `test-seti/` (300 örnek, 2 orijin, K-16); README açıklaması T-12 |
| G-06 | Demo videosu | 30–90 sn, kesintisiz, YouTube, yeni (görülmemiş) kayıt | MVP | ☐ |
| G-07 | README tüm başlıkları dolu, kişisel bilgi yok | Gözden geçirme + kontrol.py | MVP | ☐ |

## Veri

| Kimlik | Gereksinim | Kabul ölçütü | Öncelik | Durum |
|---|---|---|---|---|
| G-10 | IMU akışı O1'e ulaşır ve kaydedilir | Uçuşta 1.66 kHz ivme+jiroskop (K-13); 60 sn kayıtta örnek kaybı < %1; örnek no + zaman damgası | MVP | ◐ uçuşta 1.66 kHz PC'ye doğrulandı (18–19 Ara, 20+ uçuş: kayıp %0–0,5, bir kayıtta %5); O1 alıcısıyla uçuşta denenmedi |
| G-11 | PWM komutları akışta | Her pakette 4 motor PWM değeri | MVP | ☑ uçuş kayıtlarında (18–19 Ara) |
| G-12 | Her kayıt etiket dosyasıyla | `kayit_xxx.json`: motor, arıza türü, düzenek (stand/uçuş), tarih, drone kimliği, pil gerilimi | MVP | ◐ etiket dosya adında; json'da drone kimliği ve pil gerilimi var (K-15); motor/arıza alanları T-06'da |
| G-14 | Veri seti uçuştan, iki drone'dan | Eğitim ve test verisi iki Tafo V2'nin uçuşundan, uçuş IMU ayarıyla (profil 0, K-13); her drone için sağlıklı (orijin) ve bantlı uçuşlar (K-14) | MVP | ◐ **Veri donduruldu (19 Ara 18.10): 42 uçuş.** 554619: 31 uçuş, 8 orijin (5'inde bantlı uçuş), bantsız 9, m1 5, m2 5, m3 5, m4 6, dört motor 1. 544799: 11 uçuş, 3 orijin, bantsız 4, m1 2, m2 1, m3 1, m4 3. Çıkarılan 12 kayıt (orijinsiz pervane değişimi sonrası 6, havada kalamayan < 10 s 6) `imu_kayit/_silinen/`. Ardışık bantsız uçuşlar aynı pervaneyle (16:05+16:08, 16:37+16:47) tek orijin; 544799 11:53–12:04 uçuşlarının orijini 12:08 |
| G-15 | Kayıtta pil gerilimi ve drone kimliği | Her IMU örneğinde `vbat_v`; json'da `drone_id` (K-15) | MVP | ☑ araç hazır (19 Ara); gerçek Windows'ta drone kimliği okuması bekleniyor |
| G-13 | Kontrol döngüsü bozulmaz | MVP: akış açık/kapalı karşılaştırmasında 1 kHz tetik → stabilizer gecikmesi 1 ms'yi aşma oranı (`imuStr.stabLat1000`) en fazla 0,1 puan artar (`imu_akis_izle.py`). Final: gecikme kuyruğu (>500 µs) da kapalı düzeyine iner; SystemView ile jitter | MVP / Final | ◐ MVP geçti (18 Ara, gaz %0/50/70, 20 s/faz): >1 ms %0 → %0,005–0,010; ama >500 µs %0,18–0,27 → %0,66–0,78, max ~750 → 1040–1230 µs, uçuş okuması max ~70 → 270–320 µs. Olası neden: 100 paket/s Wi-Fi/lwIP yükü (doğrulanmadı) |

## Model

| Kimlik | Gereksinim | Kabul ölçütü | Öncelik | Durum |
|---|---|---|---|---|
| G-20 | Baseline: FFT + karar ağacı | Uçuş bazlı ayrılmış testte macro-F1 raporlandı | MVP | ☑ K-17: ağaç 0,31, kural 0,57, lojistik 0,60 (test); test-seti/ lojistik 0,622 |
| G-21 | Ana model: 1D CNN, INT8 | Test macro-F1 ≥ baseline; TIDL INT8 ile CPU FP32 farkı ≤ 3 puan | MVP | ◐ K-18: CPU FP32 test-seti 0,619 (lojistik 0,622, ağaç 0,305); TIDL INT8 bekleniyor |
| G-22 | Pencere başına gecikme | p95 < 20 ms (ön işleme dahil) | MVP | ◐ PC'de p95 0,41–0,46 ms (baseline); O1'de T-13 |
| G-23 | Yanlış alarm kontrolü | Sağlam kayıtlarda alarm seviyesi (N/M filtre sonrası) yanlış alarm oranı raporlandı | MVP | ☐ |
| G-24 | Orijine göre anomali skoru (K-14) | Görülmemiş arıza türünde skor eşiği aşar; yeni drone'un sağlıklı halinde yanlış alarm raporlanır | Final | ☐ ilk sınama: yeni drone'un sağlıklı hali %72–100 "sağlıklı" |
| G-25 | Drone dışı değerlendirme | Bir drone tamamen dışarıda bırakılarak macro-F1 ve yanlış alarm raporlanır; uçuş içi rastgele bölme raporlanmaz | MVP | ◐ ilk ölçüm: drone dışı 5 sınıf %34–43; set dışı (aynı drone) %65–70 |
| G-26 | Motor arızaları | Motor verim kaybı (ör. aşınmış motor), eğik mil, gevşek montaj sınıfları | Final | ☐ |

## Uygulama

| Kimlik | Gereksinim | Kabul ölçütü | Öncelik | Durum |
|---|---|---|---|---|
| G-30 | Canlı çıkarım | O1, UDP akışını alıp pencere pencere sonuç üretir | MVP | ☐ |
| G-31 | Kullanıcıya uyarı | Motor + arıza + yapılacak iş gösterilir ("M3 pervanesini değiştir"). MVP'de O1'in sunduğu basit web sayfası, Final'de mobil uygulama | MVP / Final | ☐ |
| G-32 | Çoklu drone izleme | ≥ 2 drone eşzamanlı | Final | ☐ |

## Açık sorular

- S-4: Yerde motor motor standart bakım testi → **ertelendi** (19 Ara): önce uçuş verisi toplanır; T-31 bekliyor.
- S-5: ~~Hangi kayıt hangi drone?~~ → **Drone kimliğiyle çözüldü (19 Ara 17.45).** Veri, isimlere göre değil karta göre
  iki gruba ayrılıyor: **554619** (ODR 1671 Hz, hover yanal ivme −0.04 g, roll ofseti −2,9°): 18 Ara tümü, 19 Ara
  sabah öneksiz, 15:23/15:25 ve 16:37 sonrası "Dron_B"; **544799** (1652 Hz, sahte yanal ivme +0,06…+0,41 g):
  öğlen "Dron_B" ve 16:05 sonrası "Dron_A". Veri seti drone kimliğiyle etiketlenir (kimliksiz eski kayıtlar ODR'den).
  544799'un IMU sahte eğim sorunu **sürüyor** ("aşırı sola çekiyor" uçuşları); düzelmiş görünen uçuş diğer karttı.
- S-1: Sınıf seti nedir? Tam set 4 motor × 3 arıza + sağlam = 13 sınıf. MVP için daraltma
  (ör. sağlam + 4 motor × "bantlı" = 5 sınıf) gerekebilir → K-03.
- S-2: ~~Motorların dönüş frekansı~~ → pervanesiz %70'te 1× ≈ 360–400 Hz, 3× ≈ 1.1–1.2 kHz (K-02, çözüldü).
  Pervaneli ve farklı gaz seviyelerinde T-05 kayıtlarıyla yeniden ölçülür.
- S-3: ~~Takım adı~~ → `nebula-asd` (çözüldü).
