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
| G-10 | IMU akışı O1'e ulaşır ve kaydedilir | ≥ 1.66 kHz (hedef 3.33 kHz) ivme+jiroskop, paket kaybı < %1, sıra no + zaman damgası | MVP | ☐ |
| G-11 | PWM komutları akışta | Her pakette 4 motor PWM değeri | MVP | ☐ |
| G-12 | Her kayıt etiket dosyasıyla | `kayit_xxx.json`: motor, arıza türü, düzenek (stand/uçuş), tarih | MVP | ☐ |
| G-13 | Kontrol döngüsü bozulmaz | Akış açıkken 1 kHz rate döngüsü jitter'ı ölçüldü (SystemView) | Final | ☐ |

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
- S-2: Motorların dönüş frekansı ne aralıkta? (ODR seçimini belirler → K-02)
- S-3: ~~Takım adı~~ → `nebula-asd` (çözüldü).
