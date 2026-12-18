# 04 — Görevler ve takvim

Bugün 18 Aralık; teslim 20 Aralık 23.59. **~2,5 gün var.** Bu yüzden plan iki dilime ayrıldı:
MVP (teslim için kritik yol) ve Final (finalist olunursa 21 Ocak'a kadar).

Orijinal plandaki 1. aşama (SystemView ile zamanlama analizi) ve tüm uçuşlarda veri toplama MVP'nin
kritik yolunda değil. MVP veri toplamayı **test standında** yapar; demo uçuşu sona kalır.

## MVP — kritik yol

| Kimlik | Görev | Karşıladığı | Gün | Durum |
|---|---|---|---|---|
| T-01 | Fork'ta `takimlar/nebula-asd/` oluştur, Actions'ı aç, docs/ ekle | G-01 | 18 Ara | ☐ |
| T-02 | Kartı referans ortama göre kur, `TIDLExecutionProvider` görünüyor mu doğrula | G-04 | 18 Ara | ☐ |
| T-03 | ESP32-S3: LSM6DSL FIFO 3.33 kHz, düşük öncelikli task, UDP paketleri (yerde, pervanesiz) | G-10, G-11 | 18 Ara | ☐ |
| T-04 | O1: UDP alıcı + kayıt aracı + etiket json | G-10, G-12 | 18 Ara | ☐ |
| T-05 | Standda kayıt: sağlam + her motor için bantlı (MVP sınıf seti, K-03), sınıf başına ≥ 5 kayıt × 60 sn, farklı gaz seviyeleri | G-12 | 19 Ara sabah | ☐ |
| T-06 | Pencereleme + FFT + uçuş bazlı ayrım; test-seti/ üret | G-05 | 19 Ara | ☐ |
| T-07 | Baseline karar ağacı + rapor | G-20 | 19 Ara | ☐ |
| T-08 | 1D CNN eğit, ONNX'e aktar | G-21 | 19 Ara | ☐ |
| T-09 | edgeai-tidl-tools ile INT8 derle, kartta CPU vs TIDL karşılaştır | G-04, G-21, G-22 | 19 Ara akşam | ☐ |
| T-10 | `degerlendir.sh` + `src/degerlendir.py` → sonuc.json | G-02, G-03 | 20 Ara sabah | ☐ |
| T-11 | Canlı çıkarım + N/M filtre + basit uyarı web sayfası (telefondan açılır) | G-30, G-31, G-23 | 20 Ara | ☐ |
| T-12 | README'yi doldur (katman dağılımı, metrik gerekçesi, veri niteliği, sonuç tablosu) | G-07 | 20 Ara | ☐ |
| T-13 | Kartta `calistir.py` → basarili; kontrol.py temiz | G-01, G-02 | 20 Ara | ☐ |
| T-14 | Demo videosu (yeni kayıt, bant yapıştır → uyarı), YouTube, form | G-06 | 20 Ara 21.00'e kadar | ☐ |

Emniyet payı: Form 20 Aralık 21.00'de gönderilmiş olsun. Sonradan iyileştirme fork'a commit'lenebilir
ama jüri neyi esas alacağını şartnamede kontrol edin.

## Final — finalist olunursa

| Kimlik | Görev | Karşıladığı |
|---|---|---|
| T-20 | SystemView ile 1 kHz döngü jitter'ı, Wi-Fi açık/kapalı | G-13 |
| T-21 | Tam sınıf seti: çentikli, eğri pervaneler; gerçek uçuş verisi | G-21 |
| T-22 | Devire göre normalizasyon, veri artırma | G-21 |
| T-23 | Otokodlayıcı ile bilinmeyen arıza skoru | G-24 |
| T-24 | Mobil uygulama | G-31 |
| T-25 | Çoklu drone | G-32 |
| T-26 | Final sunumu ve canlı uçuş demosu | — |
