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
- **Karar:** 3.33 kHz (motor devri ölçülünce kesinleşir). **K-13 ile değişti:** uçuşta 3.33 kHz denendi,
  drone havada kalamadı; veri 1.66 kHz uçuş ayarıyla toplanıyor.
- **Gerekçe:** ~1.6 kHz'e kadar bant; Wi-Fi yükü ≈ 40 KB/s. Ölçüm (6.66 kHz yakalama, 13 Ara):
  1× ≈ 360–400 Hz, 3× ≈ 1.1–1.2 kHz → 3.33 kHz yeterli, 1.66 kHz değil.
- **Durum:** kabul, ölçümle doğrulandı (2026-12-18); uçuş için K-13 ile değişti (2026-12-18)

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
- **Durum:** kabul (2026-12-18). K-08'in yerini alır. **Veri toplamada K-13 ile değişti:** veri profil 0
  (uçuş ayarı, LPF2 açık) ile toplandı; firmware varsayılanı (profil 1) değişmedi.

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
- **Durum:** tezgah deneyi yapılmadı; yerine uçuşta profil 4 ve profil 0 denendi (K-13, 2026-12-18).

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
- **Durum:** kabul (2026-12-18). **Uygulamada değişti (2026-12-18/19):** uçuşların hepsi iki Tafo V2
  (LSM6DSL) drone ile yapıldı (K-15); V1/MPU6050 desteği firmware'de kalıyor, veri setinde yok.

## K-13: Uçuşta IMU ayarı = uçuş ayarının birebir aynısı (profil 0); 3.33 kHz yalnız FIFO beslemeli uçuş yolu ile
- **Bağlam (ölçüm, 2026-12-18 22:44, V2):** Profil 4 (3.33 kHz, dijital filtre yok) ile uçuşta drone havada
  kalamadı; jiro salınımı büyüyerek ±2000 dps sınırına dayandı. Akış kayıpsızdı (0 kayıp, 3342 Hz).
  Neden: gövdede ~920 Hz titreşim (motorlar %7'de bile var). Jiro LPF1 kapalıyken uçuş yolu 1 kHz'te son
  register değerini okuyor; 920 Hz 60–140 Hz'e katlanıyor ve yazılım 80 Hz LPF'si bunu geçiriyor. Kayıt
  üzerinde benzetim: yerde %13 PWM'de uçuşun gördüğü sahte jiro 10–31 dps RMS (gerçek < 80 Hz içerik ~2 dps;
  profil 1 benzeri ayarla ~2–3 dps). Profil 5 de çözmez (yalnız ivme analog filtresini değiştirir).
- **Seçenekler:** (a) profil 0 (uçuş ayarının birebir aynısı: CTRL1_XL 0x85, CTRL8_XL 0x80, CTRL2_G 0x8C,
  CTRL4_C 0x0E), (b) profil 1 (K-10 b), (c) uçuş yolunu FIFO'dan besleyip yazılım kenar yumuşatma
  filtresiyle 1 kHz'e indirmek; akış ham 3.33 kHz kalır.
- **Karar:** Veri toplama ve model (a) profil 0 ile. (c) takım tarafından onaylandı ama uygulanmadı (T-28).
- **Gerekçe:** (a) uçuşu hiç değiştirmez; model, sahada her drone'un zaten ürettiği sinyalle çalışır.
  1P (~305 Hz) ve 2P (~610 Hz) jiro LPF1'den zayıflayarak geçiyor ve arıza imzası ölçülebiliyor (K-14).
  Sınır: ~833 Hz üstü görünmez; 920 Hz titreşim 1.66 kHz'te ~750 Hz'e katlanmış görünür (ODR sabit kaldıkça tutarlı).
- **Not:** (c) uygulanırsa akış biçimi değişir; profil 0 ile toplanan veriyle eğitilen model o akışla uyumlu olmaz.
- **Durum:** kabul (2026-12-18). K-02 (uçuş için) ve K-10 (veri toplama ayarı) bunu esas alır.

## K-14: Hedef: bakımda motor ve pervane sağlık kontrolü; drone başına "orijin" referansı
- **Bağlam (2026-12-19, takım kararı):** Sağlıklı uçabilen drone'ların kendi halleri birbirinden farklı.
  Ölçüm: Drone A ile eğitilen model Drone_B'de 5 sınıf %43 doğruluk verdi ve Drone_B'nin sağlıklı uçuşunun
  her penceresini "m1_bant" saydı (Drone_B sağlıklıyken M2 +6, M1 −7 PWM puanı; Drone A'da M3 +4…+7).
  Mutlak değerlere bakan modelin yeni bir drone'da çalışması beklenmiyor.
- **Karar:** Edge-AI sistemi bakım sürecinde motor ve pervane sağlığını denetler. Her drone için uçabilir ve
  sağlıklı kabul edilen bir **orijin** durumu alınır; sonraki ölçümler buna göre değerlendirilir. Drone,
  oturum protokolündeki kimliğiyle tanınır (Wi-Fi ağ adının son 6 hanesi). Pervane arızalarının yanında
  motor arızaları (verim kaybı, eğik mil, yatak, gevşek montaj) da kapsama girer (Final).
- **Önerilen yapı:** (1) **Anomali skoru:** ölçümün orijinden uzaklığı, orijinin normal salınımına göre
  (eğitim gerektirmez, her drone'a taşınır, görülmemiş arızayı da yakalar). (2) **Teşhis:** sapma
  vektöründen motor ve arıza türü (etiketli bant/aşınmış motor verisiyle eğitilir).
- **İlk sınama (az veri, yön gösterici):** kendi bantsız uçuşuna göre sapma kullanılınca yeni drone'un
  sağlıklı hali %72–100 doğru "sağlıklı" bulundu (mutlak modelde %0); motor yerelleştirme %34–41'de kaldı
  (eğitim verisindeki tutarsız bant imzaları ve tek, kısa referans uçuşu).
- **Koşullar:** orijin birkaç tekrarla alınır (normal salınım bilinmeli); ölçüm koşulları sabit
  (aynı prosedür, pil aralığı); bakım işleminden (pervane/motor değişimi, lehim) sonra orijin yenilenir;
  ilk orijin saklanır (yavaş aşınma kaçmasın).
- **Açık:** Yerde motor motor standart test (PWM basamakları, devir = 1P frekansı) önerildi; önce uçuş verisi
  toplanacağı için ertelendi (19 Ara, T-31).
- **Drone kimliği (19 Ara):** isimler gün içinde karıştı; veri Wi-Fi kimliği / IMU ODR parmak iziyle iki karta
  ayrıldı (554619, 544799; S-5). Değerlendirme ve orijin drone kimliğine göre yapılır.
- **Genişletilmiş veri (19 Ara 16.05–17.30, pervane değişimi + manevra + farklı pil):** 52 uçuş, 4457 pencere.
  Drone dışı (bir drone dışarıda) 5 sınıf macro-F1: mutlak 0,09–0,22 (sağlıklıda yanlış alarm ~%100); drone
  orijinine göre 0,23–0,47 (yanlış alarm %12–28). Aynı drone içinde uçuş dışı 0,42–0,53. Eğitimsiz kural
  "orijine göre PWM'i en çok artan motor = arızalı motor": 23/35 uçuş doğru (%66; şans %25). Hatalar çoğunlukla
  pervane değişiminden sonra orijin yenilenmeden yapılan uçuşlarda (M2+M4 / M1+M3 çapraz yaw deseni).
- **Durum:** kabul (2026-12-19). 01 ve G-14 bunu esas alır.

## K-15: Veri toplama aracı ve kayıt içeriği
- **Bağlam:** Uçuş verisi O1'deki `alici.py`/`kaydet.py` yerine PC'de `Ucus_Kontrol_Yazilim/Python-Scripts/
  ucus_imu_kayit.py` (edge-ai dalı) ile toplandı. Paket biçimi aynı (v1).
- **Kayıt içeriği:** ham paketler (.bin, çökmeye dayanıklı), .csv/.npz (t_s, örnek no, ham ve ölçekli ivme/jiro,
  4×PWM %, pil gerilimi `vbat_v`), .json özet. Pil gerilimi ve 50 Hz uçuş telemetrisi (tutum, istenen değer,
  gaz komutu, PID çıktıları) izleyici aboneliğinden (`OBSERVE 0x06`, kilit almaz, firmware değişikliği yok);
  iki drone saati PC varış anıyla hizalanır (test: < 10 ms). Drone kimliği PC'nin Wi-Fi ağ adından
  (tüm drone'lar aynı IP'yi kullanır).
- **Etiket:** şimdilik dosya adında (`bantsiz`, `m1_bantli`…, `Dron_B-` öneki). G-12 biçimine (kayit.json:
  motor, ariza, duzenek) dönüştürme T-06'da yapılır.
- **Durum:** kabul (2026-12-19)

## K-16: Pencere, orijin referansı, ayrım ve test-seti/ biçimi (T-06)
- **Pencere:** 1024 örnek (1.66 kHz'te ~0,61 s), %50 örtüşme; yalnız uçuşta (4 motor ort. PWM > %35), kalkıştan
  2 s sonra, inişten 1 s önce; örnek kaybı ya da akış parçası değişimi olan pencere atılır.
- **Frekans ekseni:** drone'ların ODR'si farklı (1652 / 1671 Hz) → spektrum sabit Hz ızgarasına çevrilir
  (`src/onisleme.py`: 0–820 Hz, 256 nokta; Welch 512 örnek). Bantlar: 1P 250–360, 2P 500–720, geniş 40–250 Hz.
- **Orijin eşlemesi (K-14):** drone başına her bantsız uçuş yeni orijin; bantlı uçuş önceki son orijine bağlanır.
  Takım kararları: art arda aynı pervaneyle bantsızlar tek orijin (16:05+16:08, 16:37+16:47); önünde orijin
  olmayan bantlı uçuşlar sonraki orijine (544799 11:53–12:04 → 12:08). `training/veri_hazirla.py` içinde yazılı.
- **Referans:** orijin uçuşunun geçerli pencerelerinin ilk yarısı referans, kalanı `saglam` örnek. Aynı pencere
  hem referans hem test örneği olmaz.
- **Ayrım:** her drone'un dört motoru da içeren **en son** orijin grubu test (kural sonuçlara bakılmadan seçildi;
  "gelecekteki bakım"ı temsil eder): 554619 17:03 grubu (9 uçuş), 544799 12:08 grubu (5 uçuş). Kalan 28 uçuş eğitim.
  Eğitim ve test aynı drone'lardan ama farklı oturum/pervane setinden. Drone dışı sonuç ayrıca raporlanır (G-25).
- **test-seti/ ("Diğer"):** `ornekler/ornek_NNN.csv` (1024 satır: `ax,ay,az,gx,gy,gz` ham LSB IMU çip ekseni,
  `pwm1..pwm4` 0–65535, `vbat_mv`), `etiketler.csv` (`dosya_adi,sinif,orijin_id,fs_hz`), `orijinler.csv`
  (`orijin_id,drone_id,fs_hz,referans_sayisi`), `orijinler/<orijin_id>/r_NN.csv` (aynı biçimde referans pencereler,
  orijin başına 16). Sınıf başına 60 → 300 örnek, ~19 MB. Model bir örneği kendi orijininin referansına göre
  değerlendirir.
- **Sınır:** 544799 test grubunun M2 uçuşu 3 pencere verdi (12 s, %5 kayıp) → test M2 örnekleri 59/60 554619'dan.
  544799 eğitiminde M2 ve M3 yok.
- **Durum:** kabul (2026-12-19). T-06 çıktısı: 5724 pencere (ölçüm 4938, referans 786).

## K-17: Baseline modeller ve teslimdeki model seçimi (T-07)
- **Adaylar** (orijine göre öznitelikler, `src/onisleme.py`): (1) **kural**: orijine göre PWM'i en çok artan motor
  arızalı, en büyük artış eşiğin altındaysa saglam (tek eşik, eğitimle seçilir); (2) **karar ağacı** (spec'teki
  baseline, derinlik CV ile); (3) **lojistik regresyon** (PWM sapmaları + 1P + 2P, 16 sütun).
- **Seçim:** yalnız eğitim verisinde, orijin grubu dışarıda CV; test-seti seçimde kullanılmadı.
  CV macro-F1: kural 0,509, ağaç 0,345–0,427 (derinlik 3 en iyi), **lojistik 0,531 → seçildi**.
- **Test (K-16, tüm test pencereleri 1661):** lojistik macro-F1 0,598, yanlış alarm %22, motor yerelleştirme %64;
  kural 0,569 / %29 / %72; ağaç 0,314 / %100 (sağlamın hepsine alarm; oturumdan oturuma titreşim kaymasını arıza sanıyor).
- **test-seti/ (300 örnek, `degerlendir.sh`):** lojistik **macro-F1 0,622**, accuracy 0,63, arıza var/yok 0,85,
  yanlış alarm %22, motor yerelleştirme %69; kural 0,611; ağaç 0,305. Fark (0,598 → 0,622): test-seti orijin
  referansı 16 pencereden, eğitim/rapor tüm referans pencerelerinden.
- **Drone dışı (G-25):** kural 0,49 / 0,52; lojistik 0,40 / 0,40; ağaç 0,30 / 0,18. Başka drone'a taşımada eğitimsiz
  kural daha sağlam; öğrenilen model eğitimdeki drone'lara uyuyor.
- **Kartta:** modeller düz JSON (`model/baseline.json`), çıkarım yalnız numpy (`src/tahmin.py`). Gecikme (ön işleme +
  çıkarım, pencere başına) PC'de ~0,4 ms; O1'de T-13'te ölçülecek.
- **Not:** baseline'lar CPU'da çalışır; TIDL (G-04) ana model (T-08/T-09) ile gelir.
- **Düzeltme (19 Ara, takım):** "kural" öğrenen bir model değil (elle yazılmış mantık + tek eşik); teslim adayı
  olamaz. README'de yalnız eğitimsiz karşılaştırma tabanı olarak raporlanır. Teslim adayları: lojistik ve CNN (K-18).
- **Durum:** kabul (2026-12-19)

## K-18: Ana model: geniş + derin 1D CNN, lojistikle sıcak başlangıç (T-08)
- **Bağlam:** PyTorch bu ortamda kurulamadı → CNN numpy ile yazıldı (`training/cnn.py`: ileri/geri geçiş, Adam);
  geri yayılım sayısal türevle doğrulandı (göreli hata ~1e-8), ONNX çıktısı numpy ile aynı (fark < 1e-6).
- **Girişler:** `spektrum` 1×6×1×256 (orijine göre log-PSD farkı, kanal başına standardize), `oznitelik` 1×16
  (orijine göre PWM sapması + 1P + 2P; lojistiğin girdisi, standardize). Çıkış `logits` 1×5.
- **Ağ:** derin yol Conv(1×7,16)–ReLU–MaxPool–Conv(1×5,32)–ReLU–MaxPool–Conv(1×3,32)–ReLU–GAP–Concat(oznitelik)–
  Gemm(48→32)–ReLU–Gemm(32→5); geniş yol MatMul(oznitelik 16→5); logits = derin + geniş. ONNX opset 11, 34 KB.
- **Denemeler (5 katlı orijin dışı CV, yalnız eğitim):** lojistik 0,530; soğuk başlangıçlı CNN (yalnız derin yol)
  0,41–0,47; geniş+derin soğuk 0,45–0,48; **geniş yol lojistikle, derin çıkış sıfırla başlatılıp 3 epok ince ayar
  0,531** (8 epok 0,518). Evrişim katmanları bu veride bant özniteliklerinin ötesinde genellenen bilgi bulamadı;
  model lojistik düzeyinde kalıyor. README'de açıkça yazılır.
- **Karar:** Ana model geniş + derin CNN (sıcak başlangıç, 3 epok): CV'de lojistikten kötü değil, eğitilmiş derin
  model ve evrişim katmanları TIDL'de çalışabilir (G-04). Lojistik ve kural ek metrik olarak raporlanır.
- **Sonuç:** test (K-16, 1661 pencere) macro-F1 0,604, yanlış alarm %22; test-seti/ (300) **0,619** (lojistik 0,622),
  CPU gecikme ~0,66 ms/pencere (PC). Drone dışı (G-25): 0,40 / 0,30.
- **TIDL (T-09):** `training/tidl_derle.py` (TIDLCompilationProvider, 8 bit, kalibrasyon `model/kalibrasyon.npz`,
  100 pencere) → `model/tidl/`. `src/cnn_cikarim.py` artefakt varsa TIDLExecutionProvider kullanır
  (`NEBULA_SAGLAYICI=tidl|cpu|otomatik`). Ön işleme (FFT, orijin farkı) CPU'da.
- **Durum:** kabul (2026-12-19); TIDL derlemesi ve kartta CPU/TIDL karşılaştırması bekleniyor.
