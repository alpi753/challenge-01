# 02 — Gereksinimler

Öncelik: **MVP** = 20 Aralık teslimi için şart. **Final** = finalist olunursa 21 Ocak'a kadar.
Durum: ☐ açık, ◐ sürüyor, ☑ doğrulandı.

## Yarışma uyumu

| Kimlik | Gereksinim | Kabul ölçütü | Öncelik | Durum |
|---|---|---|---|---|
| G-01 | Takım klasörü şablona uygun | `python3 olcum/kontrol.py --takim nebula-asd` 0 hata | MVP | ☐ |
| G-02 | Kartta uçtan uca değerlendirme | `sudo python3 olcum/calistir.py --takim nebula-asd` → `basarili` | MVP | ☐ |
| G-03 | Çıkarım tamamen O1'de, internetsiz | `degerlendir.sh` internetsiz modda geçer | MVP | ☐ |
| G-04 | Model TIDL hızlandırıcısında çalışır | ONNX Runtime `TIDLExecutionProvider` ile çalışıyor; README'de katman dağılımı | MVP | ☐ |
| G-05 | `test-seti/` eğitimde kullanılmamış uçuş/kayıtlardan | Ayrım listesi `training/` altında; README'de açıklama | MVP | ☐ |
| G-06 | Demo videosu | 30–90 sn, kesintisiz, YouTube, yeni (görülmemiş) kayıt | MVP | ☐ |
| G-07 | README tüm başlıkları dolu, kişisel bilgi yok | Gözden geçirme + kontrol.py | MVP | ☐ |

## Veri

| Kimlik | Gereksinim | Kabul ölçütü | Öncelik | Durum |
|---|---|---|---|---|
| G-10 | IMU akışı O1'e ulaşır ve kaydedilir | Uçuşta 1.66 kHz ivme+jiroskop (K-10); 60 sn kayıtta örnek kaybı < %1 (`alici.py` özeti); örnek no + zaman damgası | MVP | ◐ tezgahta 3.33 kHz kayıpsız doğrulandı; uçuşta 1.66 kHz bekleniyor |
| G-11 | PWM komutları akışta | Her pakette 4 motor PWM değeri | MVP | ☐ |
| G-12 | Her kayıt etiket dosyasıyla | `kayit_xxx.json`: motor, arıza türü, düzenek (stand/uçuş), tarih | MVP | ☐ |
| G-14 | Veri seti uçuştan | Eğitim ve test verisi havada uçan drone'un IMU'sundan (model uçuşta çalışacak). Tezgah verisi en fazla ön eğitim/yardımcı; `test-seti/` yalnız uçuş kayıtlarından | MVP | ☐ |
| G-13 | Kontrol döngüsü bozulmaz | MVP: akış açık/kapalı karşılaştırmasında 1 kHz tetik → stabilizer gecikmesi 1 ms'yi aşma oranı (`imuStr.stabLat1000`) en fazla 0,1 puan artar (`imu_akis_izle.py`). Final: gecikme kuyruğu (>500 µs) da kapalı düzeyine iner; SystemView ile jitter | MVP / Final | ◐ MVP geçti (18 Ara, gaz %0/50/70, 20 s/faz): >1 ms %0 → %0,005–0,010; ama >500 µs %0,18–0,27 → %0,66–0,78, max ~750 → 1040–1230 µs, uçuş okuması max ~70 → 270–320 µs. Olası neden: 100 paket/s Wi-Fi/lwIP yükü (doğrulanmadı) |

## Model

| Kimlik | Gereksinim | Kabul ölçütü | Öncelik | Durum |
|---|---|---|---|---|
| G-20 | Baseline: FFT + karar ağacı | Uçuş bazlı ayrılmış testte macro-F1 raporlandı | MVP | ☐ |
| G-21 | Ana model: 1D CNN, INT8 | Test macro-F1 ≥ baseline; TIDL INT8 ile CPU FP32 farkı ≤ 3 puan | MVP | ☐ |
| G-22 | Pencere başına gecikme | p95 < 20 ms (ön işleme dahil) | MVP | ☐ |
| G-23 | Yanlış alarm kontrolü | Sağlam kayıtlarda alarm seviyesi (N/M filtre sonrası) yanlış alarm oranı raporlandı | MVP | ☐ |
| G-24 | Bilinmeyen arıza skoru (otokodlayıcı) | Görülmemiş arıza türünde skor eşiği aşar | Final | ☐ |

## Uygulama

| Kimlik | Gereksinim | Kabul ölçütü | Öncelik | Durum |
|---|---|---|---|---|
| G-30 | Canlı çıkarım | O1, UDP akışını alıp pencere pencere sonuç üretir | MVP | ☐ |
| G-31 | Kullanıcıya uyarı | Motor + arıza + yapılacak iş gösterilir ("M3 pervanesini değiştir"). MVP'de O1'in sunduğu basit web sayfası, Final'de mobil uygulama | MVP / Final | ☐ |
| G-32 | Çoklu drone izleme | ≥ 2 drone eşzamanlı | Final | ☐ |

## Açık sorular

- S-1: Sınıf seti nedir? Tam set 4 motor × 3 arıza + sağlam = 13 sınıf. MVP için daraltma
  (ör. sağlam + 4 motor × "bantlı" = 5 sınıf) gerekebilir → K-03.
- S-2: ~~Motorların dönüş frekansı~~ → pervanesiz %70'te 1× ≈ 360–400 Hz, 3× ≈ 1.1–1.2 kHz (K-02, çözüldü).
  Pervaneli ve farklı gaz seviyelerinde T-05 kayıtlarıyla yeniden ölçülür.
- S-3: ~~Takım adı~~ → `nebula-asd` (çözüldü).
