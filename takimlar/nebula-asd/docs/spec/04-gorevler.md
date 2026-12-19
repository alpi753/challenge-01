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
| T-05b | Tezgahta filtre profili deneyi (K-11, K-12) | G-14 | 18–19 Ara | ✕ yapılmadı; uçuşta profil 4 başarısız, profil 0 seçildi (K-13) |
| T-05 | Uçuşta kayıt (K-13, K-14): her drone için orijin (sağlıklı) + her motor bantlı; karışık sıra, pil değişimi, araya orijin tekrarı | G-12, G-14 | 19 Ara | ◐ Drone A 17 uçuş, Drone_B 7 uçuş; kalan: lehim sonrası Drone_B, karışık sıra, çoklu orijin |
| T-05a | Firmware: uçuşta akış (K-10 b); akış kapalı/açık karşılaştırması | G-10, G-13, G-14 | 18–19 Ara | ◐ uçuşta akış çalışıyor (V2); `imu_akis_izle.py` uçuş karşılaştırması yapılmadı |
| T-15 | PC kayıt aracı `ucus_imu_kayit.py`: kayıt, çözme, pil gerilimi, telemetri, drone kimliği (K-15) | G-10, G-12, G-15 | 18–19 Ara | ☑ sahte drone testleri; edge-ai dalında, commit edilmedi |
| T-16 | Veri analizi: profil 4 hatası, bantlı/bantsız, set dışı ve drone dışı ilk sınama | G-14, G-25 | 18–19 Ara | ☑ sonuçlar K-13, K-14'te |
| T-06 | Pencereleme + FFT + uçuş bazlı ayrım; test-seti/ üret | G-05 | 19 Ara | ☑ `training/veri_hazirla.py`, `src/onisleme.py` (K-16): 42 uçuş → 5724 pencere; test-seti/ 300 örnek; `kontrol.py` test-seti uyarısı yok |
| T-07 | Baseline karar ağacı + rapor | G-20 | 19 Ara | ☑ `training/baseline.py` (kural / ağaç / lojistik, CV seçimi), `training/baseline_rapor.json`, `model/baseline.json` (K-17) |
| T-08 | 1D CNN eğit, ONNX'e aktar | G-21 | 19 Ara | ☑ `training/cnn.py` (numpy, sıcak başlangıç), `model/cnn.onnx`, `model/cnn.json`, `model/kalibrasyon.npz` (K-18) |
| T-09 | edgeai-tidl-tools ile INT8 derle, kartta CPU vs TIDL karşılaştır | G-04, G-21, G-22 | 19 Ara akşam | ◐ `training/tidl_derle.py` hazır; derleme (PC Docker ya da kart) bekleniyor |
| T-10 | `degerlendir.sh` + `src/degerlendir.py` → sonuc.json | G-02, G-03 | 20 Ara sabah | ◐ baseline ile çalışıyor (PC/Linux, yalnız numpy): macro_f1 0,6221; kartta T-13 |
| T-11 | Canlı çıkarım + N/M filtre + basit uyarı web sayfası (telefondan açılır) | G-30, G-31, G-23 | 20 Ara | ☐ |
| T-12 | README'yi doldur (katman dağılımı, metrik gerekçesi, veri niteliği, sonuç tablosu) | G-07 | 20 Ara | ☐ |
| T-13 | Kartta `calistir.py` → basarili; kontrol.py temiz | G-01, G-02 | 20 Ara | ☐ |
| T-14 | Demo videosu (yeni kayıt, bant yapıştır → uyarı), YouTube, form | G-06 | 20 Ara 21.00'e kadar | ☐ |

**Durum (19 Ara 16.00):** Veri tarafı ilerledi, T-06 → T-14 açık. Takım kararı: uçuş verisi toplama
bitince T-06'ya geçilir; yerde motor testi (T-31) bekler. Teslime ~32 saat var. Kritik yol:
veri dondurma (19 Ara akşam) → T-06 → T-07 → T-10 (sonuc.json) → T-13 → T-12 → T-14. T-08/T-09 (CNN + TIDL)
G-04 ve puan için gerekli; zaman yetmezse README'de durum açıkça yazılır.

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
| T-28 | Uçuş yolunu FIFO'dan besle: 3.33 kHz örnekler yazılım kenar yumuşatma LPF'sinden geçip 1 kHz'e iner; akış ham 3.33 kHz kalır (K-13 (c), onaylı) | G-13, G-21 |
| T-29 | Güvenlik: çarpma/devrilme sonrası motorlar durmuyor (18 Ara kazası: drone yerde hareketsizken ~7 s M4 %100, M2 %30) — devrilme/çarpma algılayıp motor kesme incelenir | — |
| T-30 | Motor arızası verisi: aşınmış/kazadan çıkmış motorlar, gevşek montaj; isteğe bağlı firmware'de tek motor çıkış ölçekleme | G-26 |
| T-31 | Yerde motor motor bakım testi (öneri, K-14 açık) | G-24, G-26 |
| T-27 | Akışın gecikme kuyruğu: paket hızını düşür (≤ 120 örnek/paket, ~28 paket/s), Wi-Fi/lwIP ile sensör+stabilizer görevlerini ayrı çekirdeğe sabitle; açık/kapalı yeniden ölç | G-13 |
