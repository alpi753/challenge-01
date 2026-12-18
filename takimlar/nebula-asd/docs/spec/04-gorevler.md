# 04 — Görevler ve takvim

Bugün 18 Aralık; teslim 20 Aralık 23.59. **~2,5 gün var.** Bu yüzden plan iki dilime ayrıldı:
MVP (teslim için kritik yol) ve Final (finalist olunursa 21 Ocak'a kadar).

Orijinal plandaki 1. aşama (SystemView ile zamanlama analizi) ve tüm uçuşlarda veri toplama MVP'nin
kritik yolunda değil. MVP veri toplamayı **test standında** yapar; demo uçuşu sona kalır.

## MVP — kritik yol

| Kimlik | Görev | Karşıladığı | Gün | Durum |
|---|---|---|---|---|
| T-01 | Fork'ta `takimlar/nebula-asd/` oluştur, Actions'ı aç, docs/ ekle | G-01 | 18 Ara | ☑ commit 72d5894 (Actions açık mı kontrol et) |
| T-02 | Kartı referans ortama göre kur, `TIDLExecutionProvider` görünüyor mu doğrula | G-04 | 18 Ara | ◐ kurulum tamam; EP listesi çıktısı buraya yazılacak |
| T-03a | Firmware: `lsm6dsl` FIFO fonksiyonları, `tafo_imu_stream.c`, `0x07` abonelik, sensör kancası (03 "IMU akışı") | G-10, G-11 | 18 Ara | ◐ kod yazıldı, derlenmedi |
| T-03b | Derle, yükle; `imu_akis_izle.py --abone` (akış kapalı/açık): veri sayaçları 0, kaçan tur artışı < 0,1 puan | G-10, G-13 | 18 Ara | ☑ gaz %0/50/70 GEÇTİ (3333 Hz, kayıpsız; gecikme kuyruğu arttı → T-27) |
| T-04a | O1: `src/alici.py` (abonelik, ayrıştırma, kayıp sayımı) + `training/kayit_araclari/kaydet.py` (imu.csv + kayit.json) | G-10, G-12 | 18 Ara | ◐ kod yazıldı |
| T-04b | Doğrulama: pervanesiz %0 / %50 / %70, 60 sn → kayıp < %1, `fs_gercek` ≈ 3333 ± 40 Hz, PWM sütunları doğru | G-10, G-11 | 18 Ara | ☐ |
| T-05b | Tezgahta filtre profili deneyi (K-11, K-12): V1'de `filtre_deneyi.py --imu mpu6050` sağlam + m1_bant, `filtre_analiz.py --cizim`; uçuş DLPF'ini seç | G-14 | 18–19 Ara | ◐ betikler hazır, V1 derlemesi bekleniyor |
| T-05 | Uçuşta kayıt (K-10): sağlam + her motor için bantlı; her uçuş bir kayıt, etiket json'u `duzenek: ucus`; test kayıtları ayrı uçuş/gün | G-12, G-14 | 19 Ara | ☐ |
| T-05a | Firmware: uçuşta akış (K-10 b), tezgah kısıtı kaldırılır; ilk uçuş akış kapalı/açık karşılaştırması (`imu_akis_izle.py --sifirla/--oku`) | G-10, G-13, G-14 | 18–19 Ara | ◐ firmware `382594a`, betik `53d1322`; derleme ve uçuş bekleniyor |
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
| T-27 | Akışın gecikme kuyruğu: paket hızını düşür (≤ 120 örnek/paket, ~28 paket/s), Wi-Fi/lwIP ile sensör+stabilizer görevlerini ayrı çekirdeğe sabitle; açık/kapalı yeniden ölç | G-13 |
