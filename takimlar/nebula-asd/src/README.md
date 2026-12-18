# src/

Kart (T3 Gemstone O1) üzerinde çalışan kod. Çıkarımın tamamı O1'de yapılır; kurulumdan sonra internet gerekmez.

| Dosya | Görev |
|---|---|
| `alici.py` | Tafo mini'den ham IMU akışını UDP ile alır (paket v1, `docs/spec/03-tasarim.md`) |

## IMU akışını deneme

1. O1'i drone'un Wi-Fi ağına bağlayın (drone IP `192.168.43.42`):
   `sudo nmcli dev wifi connect "<drone SSID>" password "<şifre>"`
2. Akış uçuşta da tezgahta da çalışır (K-10); `imuStr.enable = 1` olmalı (açılışta varsayılan).
3. `python3 src/alici.py --sure 10` saniyelik özet yazar. Durağanken bir ivme ekseni ≈ ±1 g,
   jiroskop ≈ 0 dps, hız ≈ 1000 örn/s (V1, MPU6050) ya da ≈ 1666 örn/s (V2, LSM6DSL), kayıp %0 olmalıdır.

Etiketli uçuş kaydı için: `python3 training/kayit_araclari/kaydet.py --sinif m3_bant --sure 60`
