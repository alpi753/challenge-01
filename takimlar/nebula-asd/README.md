# Nebula: Mini Dronlar için Uçta Motor ve Pervane Sağlık Kontrolü

Mini dronun uçuş sırasındaki IMU titreşiminden, dronun kendi sağlıklı hâline (orijin) göre hangi motor/pervane grubunda arıza olduğunu T3 Gemstone O1 üzerinde tespit eden bir 1B CNN.

## Problem ve kullanım senaryosu

Mini dron filolarında pervane çatlağı, pervaneye yapışan kir/bant, gevşek ya da yıpranmış motor gibi kusurlar dengesizlik yaratır. Bu dengesizlik gözle çoğu zaman fark edilmez, ama uçuşta titreşimi artırır, pil süresini kısaltır ve sonunda kazaya yol açar. Bakımda her pervaneyi ve motoru tek tek elle kontrol etmek yavaştır.

Senaryomuz bir **bakım istasyonu**: dron, istasyondaki O1 kartının ağına Wi-Fi ile bağlanır ve birkaç saniye havada asılı kalır (hover). Bu sırada dron IMU (6 eksen, ~1,65 kHz), motor PWM ve pil gerilimi verisini O1'e gönderir. O1 bu veriyi o dronun daha önce kaydedilmiş **orijin** (sağlıklı kabul edilen) uçuşuyla karşılaştırır ve beş sınıftan birine karar verir: `saglam`, `m1_bant`, `m2_bant`, `m3_bant`, `m4_bant`. Yani arıza olup olmadığını ve varsa hangi motor/pervane köşesinde olduğunu söyler.

Neden uçta (O1 üzerinde)?
- **Bant genişliği:** her dron saniyede ~20 KB ham IMU verisi üretir. Bir filonun ham verisini buluta taşımak yerine, istasyonda yalnızca kararı ve kısa özetleri saklamak yeterlidir.
- **İnternetsiz çalışma:** hangar, saha ya da araç içi bakım noktalarında bağlantı olmayabilir. Kurulumdan sonra uygulama tamamen yerel çalışır.
- **Gecikme:** karar pencere başına milisaniyeler içinde verilir; bakım operatörü sonucu dron daha havadayken görür.
- **Orijin referansları istasyonda tutulur:** her dronun sağlıklı imzası, Wi-Fi adından çıkarılan dron kimliğiyle istasyonda saklanır. Model genel bir "sağlıklı dron" tanımına değil, o dronun kendi geçmişine bakar (aşağıda "Sınırlar").

Dronun kendi işlemcisi (ESP32-S3) uçuş kontrolüyle meşgul ve bellek açısından kısıtlı olduğu için analiz dronda değil istasyonda yapılır.

## Donanım düzeneği

- **Dron:** TAFO V2 mini dron. ESP32-S3 üzerinde ESP-Drone tabanlı uçuş yazılımı; kart üstü **LSM6DSL** IMU (SPI), 4 fırçalı motor.
- **Sensör ayarı:** IMU, uçuş filtreleriyle aynı ayarda (ODR 1,66 kHz, uçuş yazılımının kendi filtreleri) FIFO'dan okunur. Uçuş döngüsü bozulmaz. Filtresiz 3,33 kHz ayarını denedik; bu ayar yüksek frekanslı gövde titreşimini uçuş döngüsüne katladığı (aliasing) için dron havada kalamadı, bu yüzden kullanılmadı.
- **Bağlantı:** Dron Wi-Fi erişim noktası açar; istasyon (O1) UDP üzerinden iki akışa abone olur: ham IMU akışı ve 50 Hz telemetri (motor PWM, pil gerilimi). Dron kimliği Wi-Fi adının (SSID) son 6 hanesinden alınır.
- **İstasyon:** T3 Gemstone O1. Kayıtların toplanması ve eğitim PC'de yapıldı.
- **Arıza benzetimi:** pervanelere farklı boyutlarda bant parçaları yapıştırılarak tek köşede kütle dengesizliği oluşturuldu. Ek olarak pervane ve motor değişimleri yapıldı.

![Düzenek](docs/duzenek.jpg)

## Kurulum ve çalıştırma

Referans ortam: T3 Gemstone OS Minimal v2026.1 (Ubuntu 22.04) + t3-gem-o1-edgeai 11.0.

Kurulum tamamlandıktan sonra uygulama internet bağlantısı olmadan çalışmalıdır.

```bash
# Kurulum (requirements.txt, apt.txt, varsa model dosyalarının indirilmesi ve kurulum.sh)
# Ek paket gerekmez: numpy ve onnxruntime referans ortamda hazır gelir. Model dosyaları model/ altındadır.
pip install -r takimlar/nebula-asd/requirements.txt

# Uygulamayı çalıştırma
# O1 dronun Wi-Fi ağına (ASD-Havacilik-Tafo-...) bağlıyken, takım klasöründen:
python3 src/canli.py --orijin-kaydet   # 1) sağlıklı (bantsız) hover: orijin referansı kaydedilir
python3 src/canli.py                   # 2) izleme: her ~0,15 s'de tahmin + son 5 pencerenin çoğunluk kararı

# Yalnız değerlendirme betiği (takım klasöründen; CPU zorunlu: NEBULA_SAGLAYICI=cpu)
TEST_SETI=test-seti CIKTI_DIZINI=/tmp/nebula bash degerlendir.sh

# test-seti/ ile değerlendirme (repo kök dizininden; degerlendir.sh'ı çalıştırır)
sudo python3 olcum/calistir.py --takim nebula-asd
```

## Model

- **Mimari:** "geniş + derin" 1B CNN, toplam ~8,2 bin parametre, pencere başına ~0,7 milyon çarpma.
  - *Derin yol (omurga):* giriş, orijine göre farkı alınmış log-güç spektrumu `[1, 6, 1, 256]` (6 IMU ekseni × 0–820 Hz, 256 frekans kutusu). Katmanlar: Conv 1×7 (16) → ReLU → MaxPool → Conv 1×5 (32) → ReLU → MaxPool → Conv 1×3 (32) → ReLU → Global Average Pool.
  - *Baş:* omurga çıktısı (32) ile 16 standartlaştırılmış öznitelik birleştirilir → Gemm 48→32 → ReLU → Gemm 32→5.
  - *Geniş yol:* 16 öznitelikten 5 sınıfa doğrudan doğrusal bağlantı; sonuç derin yolun logitlerine eklenir.
  - *Öznitelikler:* motor PWM'lerinin ortalamadan sapması, 1P (motor dönüş frekansı, 250–360 Hz), 2P (kanat geçişi, 500–720 Hz) ve 40–250 Hz geniş bantlarındaki eksen başına güç. Hepsi orijine göre farktır.
- **Model biçimi:** ONNX (opset 11). Omurga ayrı bir ONNX dosyasında; baş, numpy ile CPU'da çalışır.
- **Model dosyaları:** `model/` altında. `cnn.onnx` tam model; `cnn_omurga.onnx` omurga; `cnn.json` normalizasyon değerleri ve baş ağırlıkları; `baseline.json` karşılaştırma modelleri.
- **Görev türü:** zaman serisi (IMU titreşimi) sınıflandırması, 5 sınıf.
- **Başarım metriği ve gerekçesi:** **pencere düzeyinde macro-F1** (5 sınıf). Sınıflar dengeli, ama hataların maliyeti farklı: sağlam dronu arızalı saymak (yanlış alarm) gereksiz söküm, arızalıyı sağlam saymak kaza riski demek. Macro-F1 her sınıfın kesinlik ve duyarlılığını eşit ağırlıkla hesaba katar ve tek bir sınıfı her zaman tahmin eden bir modeli cezalandırır. Bakım açısından önemli olan iki ek ölçüyü de raporluyoruz: **yanlış alarm oranı** (sağlam pencerelerin arızalı sayılma oranı) ve **arıza var/yok doğruluğu**.
- **Eğitim verisi:** ekibin kendi topladığı veri; 2 TAFO V2 dron, 42 uçuş, 11 orijin grubu.
  - Her orijin grubu bir bantsız (sağlıklı) uçuşla başlar; ardından aynı pervane/motor takımıyla bandın tek tek M1–M4'e takıldığı uçuşlar gelir. Pervane ya da motor değiştiğinde yeni bir orijin kaydedilir.
  - Veriyi çeşitlendirmek için farklı bantlar, farklı pil seviyeleri, hover ve manevralar kullanıldı. 10 saniyeden kısa (havada kalamayan) uçuşlar ve hatalı kayıtlar çıkarıldı.
  - Uçuşlar 1024 örneklik (~0,6 s) pencerelere bölündü: toplam 5724 pencere, bunların 786'sı orijin referansı.
  - Etiket, uçuşun kayıt adından gelir (`saglam`, `mN_bant`).

  | Dron | Uçuş | Orijin | Sağlam | M1 | M2 | M3 | M4 |
  |---|---|---|---|---|---|---|---|
  | 554619 | 31 | 8 | 9 | 5 | 5 | 5 | 6 |
  | 544799 | 11 | 3 | 4 | 2 | 1 | 1 | 3 |

  Veri seti repoda paylaşılmıyor (`training/veri/` git dışında); test seti paylaşılıyor.
- **Test verisi:** `test-seti/`, 300 pencere (sınıf başına 60), CSV biçiminde.
  - Her `ornekler/ornek_NNN.csv` dosyası 1024 satırdır; sütunlar `ax,ay,az,gx,gy,gz,pwm1..pwm4,vbat_mv`.
  - `etiketler.csv` her örneğin sınıfını, orijin kimliğini ve örnekleme hızını verir. `orijinler/<id>/` altında her orijinin 16 referans penceresi vardır.
  - Test seti, her dronun 4 motoru da içeren **en son orijin grubundan** (iki orijin) oluşur. Bu gruplar eğitimde ve model seçiminde hiç kullanılmadı (orijin grubu düzeyinde ayrım). Böylece aynı uçuştan pencerelerin hem eğitimde hem testte bulunması önlendi.
- **Eğitim süreci:** PC'de, yalnız CPU ile.
  - Ağ, numpy ile yazdığımız ileri/geri yayılım ve Adam ile eğitildi (`training/cnn.py`). Gradyan denetimi yapıldı; ONNX ile numpy çıktısı arasındaki fark 2,4e-7.
  - Az veri olduğu için geniş yol, karşılaştırma için eğittiğimiz lojistik regresyonun ağırlıklarıyla başlatıldı (ılık başlangıç). Ayarlar: 3 epok, öğrenme oranı 5e-4, dropout 0,5, spektrumda ±3 kutu kaydırma ve gürültü ile veri artırma.
  - Model seçimi "bir orijin grubu dışarıda" çapraz doğrulamayla yapıldı. Eğitim birkaç dakika sürer.
  - Betik sırası: `training/veri_hazirla.py` → `training/baseline.py` → `training/cnn.py` (omurgayı `training/onnx_bol.py` ile ayırır) → `training/tidl_derle.py`.
- **Hızlandırıcıya derleme:** edgeai-tidl-tools 11_00_06_00 (AM67A, Docker), ONNX Runtime TIDLCompilationProvider, INT8, `training/tidl_derle.py`.
  - Tam model tek parça olarak "Network Optimization" aşamasını geçemedi.
  - Bu yüzden tek girişli 4B omurgayı ayırdık. Omurganın 9 düğümünün hepsi C7x'e atandı; optimizasyon da geçti (ReLU'lar evrişimlere katlandı, 3 Conv + 3 Pool kaldı).
  - Ancak x86 emülasyonunda kuantalama ve kalibrasyon aşaması, kalibrasyon verisi toplandıktan sonra sonuçlanmadı. Farklı pencere sayıları ve basit kalibrasyonla da aynı noktada durdu, bu yüzden INT8 artefaktı üretilemedi.
- **Hızlandırıcıda / CPU'da çalışan kısım:** teslim edilen sürümde **modelin tamamı CPU'da** (ONNX Runtime, FP32) çalışır. Ön işleme (Welch spektrumu, orijin farkı) ve baş da CPU'da, numpy iledir.
  - Kod TIDL'e hazırdır: `model/tidl/` altında artefakt bulunursa omurga otomatik olarak C7x/MMA'da çalışır, baş CPU'da kalır.
  - Ortam değişkenleri: `NEBULA_SAGLAYICI=tidl|cpu|otomatik`, `NEBULA_OMURGA=gap|gapsiz`.
- **Hazır model kullanıldıysa:** kullanılmadı. Model sıfırdan, kendi verimizle eğitildi.

## Sonuçlar

`olcum/calistir.py` ile `test-seti/` üzerinde, T3 Gemstone O1'de (Ubuntu 22.04.5, t3-gem-o1-edgeai 11.0, internetsiz, yalnız CPU) elde edilen sonuçlar (`sonuc.json`):

| | Değer |
|---|---|
| macro-F1 | **0,6194** |
| FPS | 102,1 |
| Gecikme ortalama / p95 (ms) | 9,80 / 10,32 |
| Yanlış alarm oranı | %21,7 |
| Arıza var/yok doğruluğu | %85,0 |
| Motor yerelleştirme | %67,8 |
| TIDL kullanıldı | hayır (0) |

Gecikme, pencere başına ön işleme (Welch spektrumu, öznitelikler, orijin farkı) ile çıkarımın toplamıdır; dosya okuma dahil değildir. Kurulum 0,5 s, 300 örneğin tamamı 7,3 s sürdü.

Aynı test setinde karşılaştırma modelleri (macro-F1 ve yanlış alarm O1 ile PC'de aynıdır):

| Model | macro-F1 | Yanlış alarm | Arıza var/yok doğruluğu |
|---|---|---|---|
| **CNN (teslim edilen)** | **0,619** | %21,7 | %85,0 |
| Lojistik regresyon (karşılaştırma) | 0,622 | %21,7 | — |
| Kural tabanlı eşik (karşılaştırma, yapay zekâ modeli değil) | 0,611 | %31,7 | — |
| Karar ağacı (karşılaştırma) | 0,305 | %100 | — |

PC'de (x86) ortalama gecikme 0,62 ms, p95 0,72 ms. Arızalı pencerelerde doğru motorun bulunma oranı (motor yerelleştirme) %67,8. Pencere düzeyinde 5 sınıf için şans düzeyi 0,20'dir.

Değerlendirme:
- CNN, yanlış alarmı kural tabanlı eşiğe göre ~10 puan düşürür. Ancak bu veri miktarında lojistik regresyondan belirgin biçimde iyi değildir. Model, lojistiğin doğrusal yolunu koruyup spektrumdaki yerel desenleri eklemek için bu şekilde tasarlandı. Bundan sonraki kazancın daha fazla veriden gelmesini bekliyoruz.
- Hızlandırıcılı ve yalnız CPU çalışmanın karşılaştırması yapılamadı, çünkü TIDL artefaktı üretilemedi (yukarıda "Hızlandırıcıya derleme"). Model küçük olduğu için (~0,7 M MAC) O1'in Arm çekirdeklerinde de rahatça gerçek zamanlı çalışıyor: bir pencere 0,6 s veriye karşılık geliyor, canlı uygulama her ~0,15 s'de karar veriyor, pencere başına işlem ise ~10 ms sürüyor (bütçenin ~%7'si). TIDL tamamlandığında beklenen kazanç, tek dronda süreden çok, bir istasyonun aynı anda birçok dronu izlerken CPU yükünün azalmasıdır.

**Sınırlar (dürüst değerlendirme):**
- Yöntem **orijine bağlıdır**. Daha önce görülmemiş bir dronda (orijini bilinse bile) başarım düşüyor: diğer dronla eğitip bu dronda test ettiğimizde macro-F1 0,30–0,40 aralığında kaldı. Bu yüzden yaklaşım, her dronun kendi sağlıklı kaydıyla çalışan bir bakım aracıdır.
- Arızalar, pervaneye yapıştırılan bantla benzetildi. Gerçek pervane çatlağı ve motor yatak aşınması ayrıca doğrulanmalıdır.
- Veri iki dron ve 42 uçuşla sınırlı. Bir dronda kart üstü IMU'nun titreşimden etkilendiği (sahte yatay ivme) görüldü; bu durum o dronun sonuçlarını zorlaştırıyor.

## Demo videosu

https://youtube.com/shorts/liP0oyjAZoE

## Bu yarışmadaki katkı

TAFO V2 mini dron ve ESP-Drone tabanlı uçuş yazılımı yarışmadan önce de vardı. Bu yarışma süresinde yapılanlar:
- Uçuşu bozmadan yüksek frekanslı IMU akışı ve telemetri aboneliği; dron kimliği, pil gerilimi ve zaman hizalaması içeren PC kayıt aracı.
- 3,33 kHz filtresiz ayarın neden uçuşu bozduğunun incelenmesi (aliasing) ve uçuş ayarıyla örnekleme kararı.
- 42 uçuşluk etiketli veri setinin toplanması ve orijin gruplarına ayrılması.
- Orijin tabanlı sağlık kontrolü yaklaşımı; öznitelik ve spektrum ön işleme.
- Karşılaştırma modelleri, geniş + derin CNN, ONNX dışa aktarımı ve O1'e taşıma.
- TIDL derleme denemesi ve omurga/baş ayrımı.

## Kullanılan yapay zekâ araçları

Claude Opus 5.5 (Anthropic) kullanıldı:
- kayıt ve analiz betiklerinin yazılması;
- uçuş verilerinin spektral analizi ve hata ayıklaması (aliasing, IMU sorunları);
- veri hazırlama, model ve değerlendirme kodu;
- TIDL derleme sorunlarının incelenmesi;
- spec belgeleri ve bu README'nin taslağı.

Uçuşlar, veri toplama, arıza benzetimi ve donanım çalışmaları ekip tarafından yapıldı. Tasarım kararları ekip tarafından verildi; kodlar ekipçe çalıştırılıp doğrulandı.

## Takım ve lisans

- **Takım:** nebula-asd
- **Takım Kaptanı:** alpi753
- **Üyeler:** alpi753
- **Danışman:** yok
- **Lisans:** Bu repodaki çalışmalar referans repodaki lisans koşullarına tabidir; [LICENSE](LICENSE) dosyasına bakın.
- **Üçüncü taraf model, veri seti ve kütüphaneler:** hazır model ya da veri seti kullanılmadı. Kütüphaneler:
  - NumPy (BSD-3-Clause)
  - ONNX Runtime (MIT; referans ortamdaki TI sürümü)
  - ONNX (Apache-2.0; yalnız eğitimde)
  - TI edgeai-tidl-tools (Texas Instruments lisansı; yalnız derleme denemesinde)
  - Veri toplamada kullanılan uçuş yazılımı ESP-Drone tabanlıdır (GPL-3.0); bu repoda yer almaz.