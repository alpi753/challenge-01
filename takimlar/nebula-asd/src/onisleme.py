"""
Ön işleme: pencere -> spektrum ve bant öznitelikleri (eğitim, değerlendirme ve canlı çıkarım ortak kullanır).

Girdi bir pencere: ham IMU (n x 6: ax, ay, az, gx, gy, gz; LSB, IMU çip ekseni), motor PWM (n x 4, 0-65535),
pil gerilimi (V) ve pencerenin gerçek örnekleme hızı fs (Hz). Drone'ların ODR'si farklıdır (1652 / 1671 Hz),
bu yüzden spektrum sabit bir Hz ızgarasına çevrilir (spec 03, K-16).

Ölçek: ivme 0.488 mg/LSB, jiroskop 70 mdps/LSB (LSM6DSL, ±16 g, ±2000 dps).
"""

import numpy as np

IVME_G_LSB = 0.000488
JIRO_DPS_LSB = 0.070

PENCERE = 1024                       # örnek (1.66 kHz'te ~0.61 s)
SPEKTRUM_HZ = np.linspace(0.0, 820.0, 256)   # sabit ızgara (Nyquist ~826-835 Hz)
FFT_PARCA = 512                      # Welch parça uzunluğu (pencere içinde %50 örtüşmeli 3 parça)

# Bantlar (Hz): 1P = motor dönüşü, 2P = kanat geçişi, geniş = uçuş döngüsünün gördüğü bölge
BANT_1P = (250.0, 360.0)
BANT_2P = (500.0, 720.0)
BANT_GENIS = (40.0, 250.0)


def olcekle(ham):
    """ham (n x 6, LSB) -> ivme g, jiro dps."""
    ham = np.asarray(ham, dtype=np.float64)
    return ham[:, :3] * IVME_G_LSB, ham[:, 3:6] * JIRO_DPS_LSB


def welch(x, fs, parca=FFT_PARCA):
    """x: n x k. Tek taraflı güç spektral yoğunluğu (birim^2/Hz) ve frekanslar."""
    x = np.asarray(x, dtype=np.float64)
    x = x - x.mean(axis=0)
    parca = min(parca, len(x))
    w = np.hanning(parca)[:, None]
    adim = parca // 2
    toplam = 0.0
    k = 0
    for i in range(0, len(x) - parca + 1, adim):
        toplam = toplam + np.abs(np.fft.rfft(x[i:i + parca] * w, axis=0)) ** 2
        k += 1
    psd = toplam / max(k, 1) / (fs * (w ** 2).sum())
    psd[1:-1] *= 2.0
    return np.fft.rfftfreq(parca, 1.0 / fs), psd


def bant_rms(f, psd, bant):
    m = (f >= bant[0]) & (f < bant[1])
    return np.sqrt(psd[m].sum(axis=0) * (f[1] - f[0]))


def spektrum(ham, fs):
    """6 x 256 log10 PSD, sabit Hz ızgarasında (CNN girişi)."""
    ivme, jiro = olcekle(ham)
    f, psd = welch(np.hstack([ivme, jiro]), fs)
    cikis = np.empty((6, len(SPEKTRUM_HZ)), dtype=np.float32)
    for k in range(6):
        cikis[k] = np.interp(SPEKTRUM_HZ, f, psd[:, k])
    return np.log10(cikis + 1e-12)


OZNITELIK_ADLARI = (
    [f"pwm_sapma_m{i}" for i in range(1, 5)]
    + [f"log_1p_{e}" for e in ("ax", "ay", "az", "gx", "gy", "gz")]
    + [f"log_2p_{e}" for e in ("ax", "ay", "az", "gx", "gy", "gz")]
    + [f"log_genis_{e}" for e in ("ax", "ay", "az", "gx", "gy", "gz")]
    + ["pwm_ort", "vbat"]
)


def oznitelikler(ham, pwm, vbat, fs):
    """Pencere başına öznitelik vektörü (baseline ve orijin farkı için). Sıra: OZNITELIK_ADLARI."""
    ivme, jiro = olcekle(ham)
    f, psd = welch(np.hstack([ivme, jiro]), fs)
    pwm_yuzde = np.asarray(pwm, dtype=np.float64).mean(axis=0) * (100.0 / 65535.0)
    return np.r_[
        pwm_yuzde - pwm_yuzde.mean(),
        np.log(bant_rms(f, psd, BANT_1P) + 1e-9),
        np.log(bant_rms(f, psd, BANT_2P) + 1e-9),
        np.log(bant_rms(f, psd, BANT_GENIS) + 1e-9),
        pwm_yuzde.mean(),
        float(vbat),
    ].astype(np.float32)


def orijine_gore(ozn, orijin_ozn):
    """Öznitelikleri drone'un orijinine (sağlıklı başlangıç) göre ifade eder (K-14).
    orijin_ozn: orijin referans pencerelerinin öznitelikleri (m x d). PWM ortalaması ve vbat mutlak kalır."""
    ref = np.median(np.asarray(orijin_ozn), axis=0)
    fark = np.asarray(ozn, dtype=np.float32) - ref
    fark[..., -2:] = np.asarray(ozn)[..., -2:]
    return fark
