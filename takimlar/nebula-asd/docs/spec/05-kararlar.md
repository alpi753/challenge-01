# 05 — Karar kaydı

Biçim: Bağlam → Seçenekler → Karar → Gerekçe → Durum (öneri / kabul / değişti).

## K-01: Ana model ailesi
- **Bağlam:** Jüri hızlandırıcı kullanımını ve model eğitmeyi puanlıyor.
- **Seçenekler:** (a) yalnız karar ağacı (CPU), (b) 1D CNN (TIDL), (c) ikisi birden.
- **Karar:** (c) — karar ağacı baseline, 1D CNN teslim edilen model.
- **Gerekçe:** Karar ağacı TIDL'de çalışmaz; CNN hem hızlandırıcıyı kullanır hem eğitim puanı getirir.
- **Durum:** kabul (2026-12-18)

## K-02: IMU örnekleme hızı
- **Bağlam:** Pervane arızası 1× ve 2× dönüş frekansında görünür; LSM6DSL ODR 1.66 / 3.33 / 6.66 kHz.
- **Karar:** 3.33 kHz (motor devri ölçülünce kesinleşir).
- **Gerekçe:** ~1.6 kHz'e kadar bant; Wi-Fi yükü ≈ 40 KB/s. Ölçüm (6.66 kHz yakalama, 13 Ara):
  1× ≈ 360–400 Hz, 3× ≈ 1.1–1.2 kHz → 3.33 kHz yeterli, 1.66 kHz değil.
- **Durum:** kabul, ölçümle doğrulandı (2026-12-18)

## K-03: MVP sınıf seti
- **Bağlam:** 2,5 günde 13 sınıflık dengeli veri toplamak gerçekçi değil.
- **Seçenekler:** (a) 13 sınıf, (b) sağlam + 4 motor × bantlı = 5 sınıf, (c) sağlam + 3 arıza türü (motor yok).
- **Karar:** (b) MVP için; Final'de (a)'ya genişler.
- **Tam set (13):** `saglam` + 4 motor (m1–m4) × 3 arıza (`bant`, `centik`, `egri`):
  saglam, m1_bant, m1_centik, m1_egri, m2_bant, …, m4_egri. Bir anda tek arızalı motor varsayılır.
- **MVP set (5):** saglam, m1_bant, m2_bant, m3_bant, m4_bant.
- **Gerekçe:** Demo senaryosu (bant → "M3 pervanesini değiştir") doğrudan bunu gösteriyor; bant
  tekrarlanabilir ve pervaneye zarar vermiyor.
- **Durum:** kabul (2026-12-18)

## K-04: Ana metrik
- **Karar:** Pencere düzeyinde macro-F1; ek olarak yanlış alarm oranı ve motor yerelleştirme doğruluğu.
- **Gerekçe:** Sınıf dengesizliğine dayanıklı; her arıza eşit önemde. Yanlış alarm kullanıcı güveni için kritik.
- **Kaynak:** Şartname metriği takıma bırakır (Değerlendirme sayfası; README md. 5). Macro-F1 standart ML
  metriğidir (scikit-learn `f1_score(average="macro")`). `fps`, `gecikme_ort_ms`, `gecikme_p95_ms`,
  `ek_metrikler` alanları `olcum/README.md`'deki sonuc.json biçiminden gelir.
- **Durum:** kabul (2026-12-18)

## K-05: Test seti biçimi
- **Karar:** "Diğer" kategorisi: `siniflar.txt` + `ornekler/*.csv` + `etiketler.csv` (dosya_adi,sinif).
- **siniflar.txt:** Test Seti Biçimleri "Ortak kurallar" gereği zorunlu: her satırda bir sınıf, modelin
  çıktı sırasıyla, numara 0'dan. İçerik K-03'teki sınıf setidir; sıra eğitim kodundaki etiket sırasıyla
  aynı olmalı (tek kaynak: `training/` bu dosyayı okur).
- **Gerekçe:** Standart biçimler görüntü odaklı; regresyon biçimine benzer yapı jüri için tanıdık.
- **Durum:** kabul (2026-12-18)

## K-06: MVP'de mobil uyarı
- **Karar:** MVP'de O1'in yerel ağda sunduğu basit web sayfası (telefondan açılır); mobil uygulama Final'de.
- **Gerekçe:** Süre. Web sayfası da internetsiz çalışır, kural ihlali yok.
- **Durum:** kabul (2026-12-18)

## K-07: IMU akışında FIFO'yu kim boşaltır, abonelik nasıl
- **Bağlam:** Uçuş yolu 1 kHz zamanlayıcıyla son örneği okuyor; 3.33 kHz'in tamamı için FIFO gerekli.
  SPI hattı sensör göreviyle paylaşılıyor.
- **Seçenekler:** (a) ayrı düşük öncelikli görev FIFO'yu 10 ms'de bir boşaltır, (b) sensör görevi her
  1 ms'de küçük parça okur, ağ işi ayrı görevde.
- **Karar:** (b). Abonelik için yeni `0x07 STREAM_IMU` komutu; mevcut `OBSERVE` (YKI telemetrisi) ile
  aynı yuvayı paylaşmaz.
- **Gerekçe:** (a)'da düşük öncelikli görev SPI kilidini ~300 µs tutar, 1 kHz döngüde öncelik dönüşmesi
  ve jitter yaratır. (b) deterministik, ~50 µs/ms; ağ gecikmesi sensör görevine dokunmaz. Ayrı abonelik,
  YKI izlerken O1'in de akış almasını sağlar.
- **Düzeltme (2026-12-18, takımın tespiti):** Kanca ilk sürümde okuma ile stabilizer teslimi arasındaydı;
  uçuş verisi etkilenmiyordu ama stabilizer her turda boşaltma süresi kadar (tipik ~100 µs, ölçülen en
  kötü 731 µs) gecikiyordu. Kanca `xSemaphoreGive(dataReady)` sonrasına taşındı (firmware `8e02741`).
- **Durum:** kabul (2026-12-18)

## K-08: Akış yalnız tezgah modunda, akışa özel filtre ayarı (YERİNİ K-10 ALDI)
- **Bağlam:** Arıza imzası 1×–3× harmoniklerde (400 Hz–1.2 kHz). Uçuş ayarında ivme analog filtresi
  400 Hz ve LPF2 ~33 Hz; bu tepeleri bastırır. Ayarı değiştirmek uçuş kestirimini etkiler.
- **Seçenekler:** (a) uçuşta da akış, uçuş ayarıyla; (b) akış yalnız tezgahta, ham ayarla.
- **Karar:** (b) MVP için. Akış: 3.33 kHz, analog 1.5 kHz, LPF2 kapalı. Kontrolcü motorları sürerse
  akış kendiliğinden durur ve uçuş ayarı geri yüklenir.
- **Gerekçe:** MVP veri toplama zaten standda (T-05). Uçuş güvenliği riske girmez. Uçuşta akış (T-21)
  Final'de, SystemView ölçümünden (T-20) sonra ayrı kararla açılır.
- **Not:** 13 Ara ölçümlerinde aynı motor için RMS oturumdan oturuma 2–10 kat değişiyor (montaj/stand).
  Stand bağlantısı sabitlenir, her kayıt json'ına `duzenek` ve `montaj` yazılır; test kayıtları farklı
  günlerden/montajlardan seçilir.
- **Durum:** kabul (2026-12-18)

## K-09: Akışın mevcut haliyle uçuş denemesi; optimizasyon sonraya
- **Bağlam:** 18 Ara tezgah ölçümü (gaz %0/50/70, 20 s/faz, `imu_akis_izle.py`): akış 3333 Hz kayıpsız;
  1 kHz tetik → stabilizer gecikmesinde 1 ms aşımı 0 → %0,005–0,010 (20 bin turda 1–2), ama >500 µs
  kuyruğu %0,18–0,27 → %0,66–0,78, en büyük gecikme ~750 → 1040–1230 µs, `readImuSample` max
  ~70 → 270–320 µs. Olası neden 100 paket/s Wi-Fi/lwIP yükü (doğrulanmadı).
- **Karar:** IMU çekme yolu şimdilik bu haliyle kalır. Sıradaki adım, O1 örnek alırken drone'un uçuşunun
  denenmesi; sonuca göre devam edilir. Akışın optimizasyonu (paket hızını düşürme, çekirdek sabitleme,
  T-27) daha sonra ele alınır.
- **Açık nokta (uçuş denemesinden önce):** Firmware K-08 gereği akışı yalnız tezgah modunda çalıştırır;
  kontrolcü motorları sürmeye başlayınca akış durur ve uçuş IMU ayarı geri yüklenir. Mevcut firmware ile
  uçuşta O1'e veri gitmez. Uçuşta akış için tezgah kısıtının kaldırılması gerekir; bu durumda IMU uçuşta
  akış ayarında çalışır (3.33 kHz, ivme analog filtre 1.5 kHz, LPF2 kapalı) ve tutum kestirimine etkisi
  ayrıca değerlendirilmelidir. Bu, K-08'i değiştiren ayrı bir karar olarak kaydedilecek.
- **Durum:** kabul (2026-12-18)

## K-10: Model uçuşta çalışır, veri seti uçuştan (K-08'i değiştirir)
- **Bağlam:** Modelin çalışma ortamı havada uçan drone (2026-12-18, takım kararı). Tezgah verisinin
  titreşim profili (stand bağlantısı, sabit PWM) uçuştan farklıdır; eğitim ve test verisi uçuştan
  toplanmalıdır (G-14). K-08 akışı yalnız tezgahta çalıştırıyordu ve uçuşta akış ayarını (3.33 kHz,
  analog 1.5 kHz, LPF2 kapalı) sınamamıştı.
- **Uçuş yolunun mevcut filtreleri:** çip: ivme analog 400 Hz + LPF2 ~33 Hz, jiro LPF1 ~155 Hz;
  yazılım (1 kHz): ivme 2. derece 30 Hz, jiro 2. derece 80 Hz (`sensors_lsm6dsl.c`).
- **Seçenekler (uçuşta IMU ayarı):**
  (a) 3.33 kHz, analog 1.5 kHz, LPF2 kapalı (tezgah akış ayarı): en zengin veri, uçuş yolunda en büyük
  değişiklik (analog kenar yumuşatma filtresi kalkar, 1 kHz okumada katlanma).
  (b) Uçuş ayarı + yalnız ivme LPF2 kapalı: ODR 1.66 kHz, analog 400 Hz, jiro LPF1 açık. Uçuş yolunda
  ivme zaten yazılımda 30 Hz süzülüyor; değişiklik en küçük. Model için ivme 1× (~300–400 Hz) görünür
  (analog filtre ~3 dB zayıflatır), 2× sınırda, 3× ve üstü yok; jiro kanalları 155 Hz'de süzülü.
  (c) (b) + jiro LPF1 kapalı: jiro da modele açılır; uçuşta jiro yalnız yazılım 80 Hz filtresine kalır.
- **Öneri:** (b). Uçuş riski en düşük; `imuAcc.lpf2 = 0` firmware'de zaten var ve 13 Ara taramasında
  denendi. MVP sınıfı (bant, dengesizlik) 1×'te iz bırakır. Final'de (c) ya da daha yüksek ODR, uçuş
  verisiyle ayrıca değerlendirilir.
- **Gerekenler:** akışın tezgah kısıtı kaldırılır; akış uçuşta seçilen ayarda çalışır (FIFO 1.66 kHz);
  tezgah kayıtları da aynı ayarla alınır (veri tutarlılığı). İlk uçuşlar akış kapalı/açık karşılaştırmalı,
  kısa ve güvenli alanda; karakutu eğim/titreşim verisiyle karşılaştırılır.
- **Karar:** (b). Firmware `382594a` (edge-ai), ölçüm betiği `53d1322`.
- **Durum:** kabul (2026-12-18). K-08'in yerini alır.

## K-11: Filtre profili deneyi (uçuş verisi için filtre seçimini ölçerek doğrulamak)
- **Bağlam:** K-10 (b) gerekçeye dayanıyor, ölçüme değil. AN5040 Şekil 2 ve 4: ivme ve jiroskopta FIFO ile
  SPI çıkışı filtre zincirinin aynı noktasından beslenir; çipte seçilen filtre hem uçuşa hem modele gider.
- **Yöntem:** Firmware `imuStr.profile` (0–5). Tezgahta (pervaneli, sabit gaz) her profil sırayla
  kaydedilir: sağlam, sonra bir pervaneye bant. `filtre_deneyi.py` (kayıt), `filtre_analiz.py` (analiz).
  Ana gösterge: kanal başına 150–700 Hz içindeki 1× tepe genliği (devir kaymasından etkilenmez); Fisher
  oranı ve tekrar dışarıda bırakmalı sınıflandırma doğruluğu (Gaussian NB). İkincil: bant spektrumu.
  | Profil | IMU ayarı | Uçuşta |
  |---|---|---|
  | 0 | uçuş ayarı aynen (LPF2 açık) | evet |
  | 1 | K-10 b: LPF2 kapalı (varsayılan) | evet |
  | 2 | 1 + jiro LPF1 kapalı | hayır |
  | 3 | 2 + ivme analog 1.5 kHz | hayır |
  | 4 | 3.33 kHz, analog 1.5 kHz, dijital filtre yok | hayır |
  | 5 | 3.33 kHz, analog 400 Hz, dijital filtre yok | hayır |
  (K-12 ile değişti: profiller uçuşta da seçilebilir; bu tablo LSM6DSL/V2 içindir.)
- **Sınır:** Tezgah verisidir; profil seçimi için göstergedir, model uçuş verisiyle eğitilir (G-14).
  Analiz yapay veriyle denendi (ayrışan: doğruluk 0,98–1,00; ayrışmayan: ~0,5), gerçek veriyle değil.
- **Durum:** deney hazır, sonuç bekleniyor (2026-12-18). Sonuca göre K-10 seçimi teyit edilir ya da değişir.

## K-12: Uçuş testleri Tafo V1 (MPU6050) ile; akış uçuşu kısıtlamaz
- **Bağlam:** Uçuş testleri V1 ile yapılacak (2026-12-18, takım kararı). V1: MPU6050 (I2C0), LiteWing
  V2.5C/V2.6.C tabanlı kart. Takım, uçuşu engelleyen bir önlem istemiyor; filtre seçimi kullanıcının.
- **Kontroller:**
  - V1 pinleri (`sdkconfig`) MPU6050 dönemindeki ilk kayıtla (`22e1533`) aynı; V2 ayarları ayrı dosyalarda
    (`sdkconfig.v2`, `sdkconfig.defaults.tafo_v2`), V1'e dokunmuyor.
  - Pinler LiteWing V2.5C ve V2.6.C IPC netlist'leriyle (U8 = ESP32-S3-WROOM-1) karşılaştırıldı: motorlar
    5/6/3/4, I2C0 SDA 11 / SCL 10, MPU_INT 12, I2C1 40/41, SPI 35/36/37/42, ADC 2, EXT 1 uyuşuyor.
    Uyuşmayanlar: LED mavi/yeşil (şema mavi = IO7, yeşil = IO9; sdkconfig mavi = 9, yeşil = 7) ve buzzer
    (şema BUZ1 = IO38, BUZ2 = IO39; sdkconfig POS = 39, NEG = 38). Uçuşu etkilemez; kartta doğrulanacak.
  - `edge-ai` V1 için derlenmiyordu: `lsm6dsl.c` yalnız `CONFIG_IMU_LSM6DSL` ile derleniyor, akış modülü
    onu koşulsuz çağırıyordu. Düzeltildi (IMU'ya göre `#ifdef`).
  - V1 uçuş ayarı MPU6050 DLPF **42 Hz** (`CONFIG_TARGET_ESP32_S2_DRONE_V1_2`); kodun açıklamasına göre
    titreşim ve dengesiz pervaneyi bastırmak için. Pervane 1× tepesi (~250–400 Hz) bu ayarda büyük
    ölçüde silinir. MPU6050 ivme çıkışı en fazla 1 kHz (Nyquist 500 Hz); en geniş DLPF 256/260 Hz.
- **Karar:** Akış MPU6050'yi destekler: FIFO yok, uçuş yolunun 1 kHz'te zaten okuduğu örnekler gönderilir
  (ek I2C yükü yok). `imuStr.profile` = DLPF: 0 uçuş ayarı (42 Hz, varsayılan), 1 = 98 Hz, 2 = 188 Hz,
  3 = 256 Hz. Profiller (LSM6DSL dahil) uçuşta da seçilebilir; firmware engellemez. Paket [27]: üst 4 bit
  IMU (0 LSM6DSL, 1 MPU6050), alt 4 bit profil.
- **Sonraki:** V1'de `filtre_deneyi.py --imu mpu6050` ile DLPF profilleri karşılaştırılır (K-11 yöntemi);
  uçuş verisi seçilen DLPF ile toplanır. DLPF genişledikçe uçuş kontrolcüsüne daha çok titreşim gider
  (yazılım LPF: jiro 80 Hz, ivme 30 Hz); uçuş davranışı karakutu ile izlenir.
- **Durum:** kabul (2026-12-18)
