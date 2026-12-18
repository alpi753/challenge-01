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

## Paket biçimi (taslak)

`uint32 sira | uint64 t_us | uint8 n | n × {int16 ax,ay,az,gx,gy,gz} | 4 × uint16 pwm`

O1 tarafında sıra numarasıyla kayıp sayılır; kayıp > %1 olan pencere atılır.

## Örnekleme (K-02)

Pervane arızası dönüş frekansında (1×) ve kanat geçiş frekansında (2× iki kanatlı pervanede)
tepe oluşturur. Nyquist gereği ODR ≥ 2 × ilgilenilen en yüksek frekans. LSM6DSL ODR seçenekleri
1.66 / 3.33 / 6.66 kHz. Mini drone motorları yüksek devirli olduğundan **3.33 kHz** hedef; dönüş
frekansı ölçülünce (S-2) kesinleşir. Bant genişliği: 3333 × 12 B ≈ 40 KB/s, Wi-Fi için sorun değil.

Devir PWM ile değiştiği için tepeler kayar: PWM pencere ortalaması modele ek giriş olarak verilir
(ya da spektrum devire göre normalize edilir — Final'de denenir).

## Pencereleme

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

Eğitim/doğrulama/test **uçuş (kayıt) bazında** ayrılır; aynı kaydın pencereleri iki tarafa düşmez.
Test kayıtları `test-seti/`'ne gider ve eğitimde hiç kullanılmaz. Ayrım listesi `training/ayrim.csv`.

## Metrik (K-04)

- **Ana metrik (`metrik_degeri`): pencere düzeyinde macro-F1.** Sınıflar dengesiz olabileceğinden ve
  her arızanın eşit önemde olmasından ötürü doğruluk (accuracy) yerine macro-F1.
- `ek_metrikler`: accuracy, motor yerelleştirme doğruluğu, sağlam kayıtlarda yanlış alarm oranı
  (N/M filtre sonrası), CPU-FP32 vs TIDL-INT8 macro-F1.
- `fps`, `gecikme_ort_ms`, `gecikme_p95_ms`: ön işleme + çıkarım, pencere başına.

## test-seti/ biçimi ("Diğer" kategorisi, README'de açıklanır)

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
