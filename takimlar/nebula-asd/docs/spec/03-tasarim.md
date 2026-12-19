# 03 — Tasarım

## Mimari

```
Tafo mini (ESP32-S3 + LSM6DSL)            T3 Gemstone O1 (yer istasyonu)                 Telefon
┌──────────────────────────┐  Wi-Fi/UDP  ┌───────────────────────────────────────┐  HTTP  ┌────────┐
│ rate döngüsü 1 kHz       │ ──────────> │ alıcı → halka tampon → kayıt (.csv)    │ ─────> │ uyarı  │
│ IMU task (FIFO, düşük    │  paket:     │ pencere → FFT (CPU) → 1D CNN (TIDL)    │        │ ekranı │
│ öncelik) 3.33 kHz        │  sıra, t,   │ → softmax (CPU) → N/M filtre → durum   │        └────────┘
│ + 4×PWM                  │  20–50 örn. │                                        │
└──────────────────────────┘             └───────────────────────────────────────┘
```

## IMU akışı: drone → O1 (T-03, T-04)

Kural sınırı (00, şartname "başka bilgisayardan işlem desteği yok"): drone yalnızca **ham sensör
verisini** gönderir. Pencereleme, FFT, normalize etme ve çıkarımın tamamı O1'dedir. Drone tarafında
hiçbir öznitelik hesabı yapılmaz.

### Bağlantı

- Drone Wi-Fi erişim noktasıdır (SSID `<taban>-XXXXXX`, IP `192.168.43.42`, UDP `2390`, en çok 3 istemci).
  O1 bu ağa istasyon olarak bağlanır; motorları süren PC (motorPowerSet betikleri) de aynı ağdadır.
- O1 akışa **abone olur**: her ≤ 1 sn'de bir `2390`'a `[0xA0, 0x07, cksum]` gönderir
  (`TAFO_SESSION_CMD_STREAM_IMU`). Abonelik oturum kilidini almaz (K-07); 3 sn paket gelmezse düşer.
  Paketler aboneliğin geldiği IP:port'a döner.
- Akış O1 abone olduğu sürece **uçuşta da tezgahta da** çalışır (K-10). Abonelik düşerse akış durur ve
  uçuş ayarı (ivme LPF2 açık) geri yüklenir.

### V1 (MPU6050) akışı (K-12)

FIFO yok; uçuş yolunun her 1 ms'de I2C'den okuduğu 14 bayt (ivme + sıcaklık + jiro) stabilizer'a
teslimden sonra akışa eklenir. 1 kHz, ±16 g, ±2000 dps (0,061 dps/LSB). Profil = DLPF (ivme ve jiro
birlikte): 0 uçuş ayarı 42 Hz (varsayılan), 1 = 98, 2 = 188, 3 = 256 Hz (jiro iç örnekleme 8 kHz,
SMPLRT_DIV 7). Akış bitince DLPF uçuş ayarına döner.

### IMU ayarı — GÜNCEL: profil 0 (K-13)

Veri ve model, uçuş ayarının birebir aynısıyla çalışır (profil 0): ivme 1.66 kHz, ±16 g, analog 400 Hz,
LPF2 açık (~33 Hz); jiro 1.66 kHz, ±2000 dps, LPF1 ~155 Hz. Akış açıkken uçuş yolu değişmez. Uçuş
kayıtlarında 1P ~285–330 Hz (gaza ve drone'a göre), 2P ~610 Hz; ~920 Hz gövde titreşimi ~750 Hz'e katlanmış
görünür. Profil 4/5 (3.33 kHz) uçuşta kullanılamaz (K-13); 3.33 kHz için T-28.

### IMU ayarı (akış açıkken, K-10 b; V2 / LSM6DSL) — eski, K-13 ile değişti

| Ayar | Uçuş (akış kapalı) | Akış açık (uçuş ve tezgah) |
|---|---|---|
| İvme ODR / ölçek / analog filtre | 1.66 kHz, ±16 g, 400 Hz | aynı |
| İvme LPF2 | açık (~33 Hz) | **kapalı** (uçuş yolunda yazılım 30 Hz LPF var) |
| Jiroskop ODR / ölçek / LPF1 | 1.66 kHz, ±2000 dps, ~155 Hz | aynı |
| FIFO | kapalı | sürekli mod, 1.66 kHz, ivme+jiro |

Model için: ivmede 1× (~300–400 Hz) görünür (analog filtre ~3 dB zayıflatır), 2× sınırda (Nyquist 833 Hz),
3× ve üstü yok; jiroskop 155 Hz'te süzülü. Tezgah kayıtları da aynı ayarla alınır.

### Firmware veri yolu

```
sensorsTask (öncelik 6, 1 kHz)                     imuStr görevi (öncelik 1, 100 Hz)
 readImuSample()  ← uçuş örneği (çıkış registerları)  halka tampondan ≤ 40 örnek al
 işle → kuyruğa koy → dataReady (stabilizer çalışır)   paketle → wifiImuStreamSend()
 tafoImuStreamSensorHook()  ← teslimden SONRA
   ├ aç/kapa geçişinde register yaz
   ├ FIFO_STATUS1..4 oku (1 SPI işlemi)
   └ FIFO'dan ≤ 30 kelime/işlem oku → halka tampon (1024 örnek, ~300 ms)
```

FIFO boşaltma sensör görevinde yapılır (K-07): SPI veri yolunda ikinci bir görevle yarış ve öncelik
dönüşmesi olmaz; ms başına ~1,7 örnek = 20 bayt, tek SPI işlemi (~50 µs). Süre `imuStr.drainUs`
log'unda izlenir.

### Paket biçimi v1 (küçük-endian, ham UDP, CRTP değil)

| Ofset | Tür | Alan |
|---|---|---|
| 0 | char[2] | `'I' 'S'` |
| 2 | u8 | sürüm = 1 |
| 3 | u8 | bayraklar: bit0 FIFO taşması, bit1 halka tampon taşması (son paketten beri), bit2 yeni akış başlangıcı (O1 yeni parça açar) |
| 4 | u16 | nominal ODR, Hz (1666) |
| 6 | u32 | paket sıra no |
| 10 | u32 | ilk örneğin mutlak örnek no'su (akış başından beri) |
| 14 | u32 | ilk örneğin okunduğu an, µs (`esp_timer`, alt 32 bit) |
| 18 | u16 × 4 | M1–M4 PWM oranı (`motorsGetRatio`, 0–65535) |
| 26 | u8 | n = örnek sayısı (≤ 40) |
| 27 | u8 | üst 4 bit IMU (0 LSM6DSL, 1 MPU6050), alt 4 bit filtre profili (`imuStr.profile`, K-11/K-12) |
| 28 | i16 × 6 × n | `ax, ay, az, gx, gy, gz`, ham LSB, **IMU (çip) ekseni** |

Ölçek: ivme 0.488 mg/LSB, jiroskop 70 mdps/LSB. Çip ekseninden gövde eksenine çevirme O1'de,
etiket dosyasındaki montaj bilgisiyle yapılır. En büyük paket 508 bayt, ~100 paket/sn ≈ 42 KB/s.

O1 kayıp hesabı **örnek no** ile yapılır (paket kaybı da FIFO/halka taşması da boşluk olarak görünür).
Zaman ekseni `örnek_no / fs_gerçek`; `fs_gerçek`, (örnek no, µs) çiftlerine doğru uydurularak bulunur
(IMU saati ±%1 sapabilir). Boşluk > %1 olan pencere atılır.

### Uygulama dosyaları

| Taraf | Dosya |
|---|---|
| Firmware | `components/drivers/spi_devices/lsm6dsl/` (FIFO okuma), `components/core/crazyflie/modules/src/tafo_imu_stream.c`, `wifi_esp32.c` (`0x07`), `sensors_lsm6dsl.c` (kanca) |
| O1 | `src/alici.py` (abonelik, ayrıştırma, kayıp/fs), `training/kayit_araclari/kaydet.py` (kayıt + etiket) |

Firmware parametreleri: `imuStr.enable` (1), `imuStr.profile` (0–5, K-11/K-13; veri toplamada 0),
`imuStr.reset`. Log'lar: `imuStr.state, odrHz,
drainUs, drainUsMax, fifoOvr, ringDrop, patErr, spiErr, pktSent, sendFail`.

### Pil gerilimi, uçuş telemetrisi ve drone kimliği (K-15)

- Kayıt aracı IMU aboneliğinin yanında aynı soketten izleyici telemetrisine abone olur
  (`[0xA0, 0x06, 0x00, 0xA6]`, kilit almaz, 50 Hz, `tafo_telemetry.c`): tutum, istenen değerler,
  gaz/PID komutları, 4×PWM, yükseklik, `pm.vbat`. İzleyici yuvası tektir (YKI "Sadece İzle" ile birlikte
  kullanılmaz).
- İki drone saati (IMU `esp_timer` µs, telemetri tick ms) PC varış anına göre hizalanır (en az gecikmeli
  paket ofseti). Pil gerilimi her IMU örneğine doğrusal aradeğerle eşlenir.
- Drone kimliği: PC'nin bağlı olduğu Wi-Fi ağ adı (`…-XXXXXX`), kayıt başı ve sonunda okunur; ham kayda
  `ID` kaydı olarak yazılır. Tüm drone'lar aynı IP'yi kullandığı için tek güvenilir ayırt edici budur.

### Kayıt dosyaları — PC aracı (K-15)

`Python-Scripts/imu_kayit/<ad>_<tarih>.{bin,csv,npz,json,png}`: csv sütunları
`t_s,ornek_no,parca,ax,ay,az,gx,gy,gz,ax_g,…,gz_dps,pwm1..pwm4 (%),vbat_v`; npz'de ayrıca `tel_*` (50 Hz)
ve `drone_id`. Aşağıdaki O1 biçimine T-06'da dönüştürülür.

### Kayıt dosyaları (O1, T-04)

```
kayitlar/<kayit_id>/
├── imu.csv     ornek_no,t_s,ax,ay,az,gx,gy,gz,pwm1,pwm2,pwm3,pwm4   (ham LSB, PWM 0–65535)
└── kayit.json  {"kayit_id", "sinif", "motor", "ariza", "duzenek", "gaz_yuzde", "odr_hz",
                 "imu_ayari", "drone_id", "montaj", "tarih", "sure_s", "ornek", "kayip_orani", "not"}
```

`kayit_id` = `<tarih-saat>_<sinif>`; kişisel bilgi içermez.

## Örnekleme (K-02)

Pervane arızası dönüş frekansında (1×) ve kanat geçiş frekansında (2× iki kanatlı pervanede)
tepe oluşturur. Nyquist gereği ODR ≥ 2 × ilgilenilen en yüksek frekans. LSM6DSL ODR seçenekleri
1.66 / 3.33 / 6.66 kHz. 13 Aralık 6.66 kHz yakalamaları (pervanesiz, %70 gaz): **1× ≈ 360–400 Hz**
(~22–24 bin dev/dk), güçlü tek harmonikler 3× ≈ 1.1–1.2 kHz ve 5× ≈ 1.9 kHz. 3.33 kHz (Nyquist 1.66 kHz)
1×–4×'ü kapsar; 1.66 kHz 2× ve 3×'ü katlar. **3.33 kHz kesin** (S-2 çözüldü). Bant genişliği: 3333 × 12 B ≈ 40 KB/s, Wi-Fi için sorun değil.

Devir PWM ile değiştiği için tepeler kayar: PWM pencere ortalaması modele ek giriş olarak verilir
(ya da spektrum devire göre normalize edilir — Final'de denenir).

## Orijin tabanlı değerlendirme (K-14)

- Her drone için orijin: birkaç tekrar sağlıklı ölçüm; öznitelik başına ortalama ve normal salınım saklanır,
  drone kimliğiyle.
- Öznitelikler orijine göre ifade edilir: PWM'in dört motor ortalamasından sapması (orijin farkı), 1P/2P bant
  RMS'lerinin ve 40–250 Hz geniş bant RMS'inin log-oranı. Pil gerilimi giriş olarak kullanılır.
- Bulgu: tek motorlu bant en güçlü PWM'de iz bırakıyor (bantlı motor +5…+8 puan); titreşim artışı
  pervane dengesizliğini gösteriyor ama uçuştan uçuşa ~2× oynuyor.
- Değerlendirme: bir drone tamamen dışarıda (G-25). Uçuş içi rastgele bölme %97–99 verir ve yanıltıcıdır.

## Pencereleme

> Güncelleme (K-13): 1.66 kHz'te 512 örnek ≈ 307 ms. Uçuş analizlerinde 1 s pencere (%50 örtüşme) kullanıldı.

- Pencere: 512 örnek (3.33 kHz'de ≈ 154 ms), %50 örtüşme.
- Giriş: 6 eksen × 256 FFT kutusu (log-genlik) + PWM ortalamaları.

## Modeller

| Model | Giriş | Çalıştığı yer | Amaç |
|---|---|---|---|
| Baseline: karar ağacı | Spektral öznitelikler (bant enerjileri, tepe frekansları, RMS, basıklık) | CPU | Karşılaştırma tabanı |
| Ana: 1D CNN | 6×256 spektrum | TIDL (INT8) | Teslim edilen model |

TIDL notu: 1D konvolüsyon, `Conv2d` ile `(1, k)` çekirdek ve `N×C×1×L` girişle ifade edilecek;
TIDL'in Conv1d desteği doğrulanana kadar bu güvenli yol. Derleme: PC'de edgeai-tidl-tools
(SDK 11.0 ile aynı sürüm), kalibrasyon için eğitim setinden ~100 pencere.
Katman dağılımı (hangi katman TIDL'de, hangisi CPU'da) derleme çıktısından README'ye yazılır.

## Veri ayrımı

> Güncel: K-16 (test = her drone'un en son tam orijin grubu; `training/kayitlar.csv`). Ek olarak drone dışı (G-25).

Eğitim/doğrulama/test **uçuş (kayıt) bazında** ayrılır; aynı kaydın pencereleri iki tarafa düşmez.
Test kayıtları `test-seti/`'ne gider ve eğitimde hiç kullanılmaz. Ayrım listesi `training/ayrim.csv`.

## Metrik (K-04)

- **Ana metrik (`metrik_degeri`): pencere düzeyinde macro-F1.** Sınıflar dengesiz olabileceğinden ve
  her arızanın eşit önemde olmasından ötürü doğruluk (accuracy) yerine macro-F1.
- `ek_metrikler`: accuracy, motor yerelleştirme doğruluğu, sağlam kayıtlarda yanlış alarm oranı
  (N/M filtre sonrası), CPU-FP32 vs TIDL-INT8 macro-F1.
- `fps`, `gecikme_ort_ms`, `gecikme_p95_ms`: ön işleme + çıkarım, pencere başına.

## test-seti/ biçimi ("Diğer" kategorisi, README'de açıklanır)

> **Güncel biçim K-16'dadır** (1024 örneklik pencere, `vbat_mv` sütunu, `orijin_id`, `orijinler/` referansları).
> Aşağıdaki ilk taslak tarihsel.

```
test-seti/
├── siniflar.txt          # saglam, m1_bant, m2_bant, ... (model çıktı sırası)
├── ornekler/
│   ├── ornek_001.csv     # 512 satır: ax,ay,az,gx,gy,gz,pwm1,pwm2,pwm3,pwm4 (ham birim, README'de)
│   └── ...
└── etiketler.csv         # dosya_adi,sinif  (ornek_001.csv,m3_bant)
```

≤ 500 pencere, eğitimde hiç kullanılmamış kayıtlardan, sınıf başına dengeli.

## Takım klasörü yerleşimi

```
takimlar/nebula-asd/
├── README.md, LICENSE, degerlendir.sh, requirements.txt, apt.txt
├── src/        alici.py (UDP), onisleme.py (FFT), cikarim.py (ORT+TIDL), sunucu.py (uyarı sayfası), degerlendir.py
├── model/      model.onnx + TIDL artefaktları (küçükse repoda, büyükse HF)
├── training/   kayit_araclari/, ozellik.py, agac.py, cnn.py, tidl_derle.py, ayrim.csv
├── test-seti/
├── docs/       spec/ (bu dosyalar) + duzenek.jpg
└── firmware/   (isteğe bağlı) ESP32-S3 IMU task kodu
```
