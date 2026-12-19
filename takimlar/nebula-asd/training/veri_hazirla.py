"""
T-06: Uçuş kayıtlarından pencere veri seti, orijin eşlemesi, eğitim/test ayrımı ve test-seti/ üretimi.

Girdi: PC kayıt aracının (Ucus_Kontrol_Yazilim/Python-Scripts/ucus_imu_kayit.py, K-15) .npz çıktıları.
Klasör alt klasörlere inilmeden taranır (çıkarılan kayıtlar `_silinen/` altında kalır).

Kurallar (spec 05: K-13, K-14, K-16):
- Sınıf dosya adından: `bantsiz` -> saglam, `mN_bantli` -> mN_bant. Dört motor bantlı ve profil 4 kayıtları alınmaz.
- Drone kimliği kayıttaki Wi-Fi kimliğinden; kimliksiz eski kayıtlarda IMU ODR parmak izinden (PARMAK_IZI).
- Orijin: drone başına zaman sırasıyla her bantsız uçuş yeni orijin başlatır; bantlı uçuşlar kendinden önceki
  son orijine bağlanır. Takım kararları BIRLESIK (aynı pervaneyle art arda bantsız -> tek orijin) ve
  "önünde orijin olmayan bantlı uçuşlar sonraki orijine bağlanır" (544799 11:53-12:04, pervane değişmedi).
- Referans: orijin grubunun ilk bantsız uçuşunun geçerli pencerelerinin ilk yarısı; kalanı saglam örnek.
- Test: her drone'un dört motoru da içeren EN SON orijin grubu (sonuca bakılmadan seçilen kural).
- Pencere: 1024 örnek, %50 örtüşme; yalnız uçuşta (4 motor ort. PWM > %35), kalkıştan 2 s sonra,
  inişten 1 s önce, örnek kaybı ve akış parçası değişimi olmayan bölgeler.

Çıktılar:
- <veri>/pencereler.npz   eğitim + test pencereleri (git dışında; training/veri/ .gitignore'da)
- training/kayitlar.csv   kayıt -> drone, sınıf, orijin, ayrım, pencere sayıları
- test-seti/              ornekler/ornek_NNN.csv, etiketler.csv, orijinler/<orijin>/r_NN.csv, orijinler.csv

Kullanım:
  python3 training/veri_hazirla.py --kaynak <imu_kayit klasörü> [--sinif-basina 60]
"""

import argparse
import csv
import re
import sys
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
from onisleme import PENCERE  # noqa: E402

ADIM = PENCERE // 2
ACIK_PWM = 35.0          # % (4 motor ortalaması)
BAS_KES_S = 2.0
SON_KES_S = 1.0
SINIFLAR = [s.strip() for s in (KOK / "test-seti" / "siniflar.txt").read_text(encoding="utf-8").split() if s.strip()]

# Kimliksiz eski kayıtlar için IMU ODR parmak izi (19 Ara, spec S-5)
PARMAK_IZI = [((1660.0, 1700.0), "554619"), ((1630.0, 1660.0), "544799")]
# Takım kararı (19 Ara): aynı pervaneyle art arda bantsız uçuşlar tek orijin
BIRLESIK = {("544799", "20261219_160819"): "20261219_160559",
            ("554619", "20261219_164752"): "20261219_163742"}


def zaman_damgasi(ad):
    return re.search(r"(\d{8}_\d{6})", ad).group(1)


def sinif_bul(ad):
    if "bantsiz" in ad:
        return "saglam"
    m = re.search(r"(m[1-4])_bantli", ad)
    return f"{m.group(1)}_bant" if m else None


def drone_bul(d, fs):
    if "drone_id" in d.files and str(d["drone_id"]):
        return str(d["drone_id"])
    for (alt, ust), kimlik in PARMAK_IZI:
        if alt <= fs < ust:
            return kimlik
    return None


def pencereler(d, fs):
    """Geçerli pencere başlangıç indeksleri."""
    pwm = d["pwm_yuzde"].astype(np.float64).mean(axis=1)
    no = d["ornek_no"].astype(np.int64)
    parca = d["parca"]
    acik = pwm > ACIK_PWM
    bas_kes, son_kes = int(BAS_KES_S * fs), int(SON_KES_S * fs)
    # ardışık uçuş bölgeleri
    sinir = np.flatnonzero(np.diff(np.r_[0, acik.astype(np.int8), 0]))
    cikis = []
    for b, s in zip(sinir[::2], sinir[1::2]):
        b, s = b + bas_kes, s - son_kes
        for i in range(b, s - PENCERE + 1, ADIM):
            sl = slice(i, i + PENCERE)
            if np.all(np.diff(no[sl]) == 1) and parca[i] == parca[i + PENCERE - 1]:
                cikis.append(i)
    return cikis


def main():
    p = argparse.ArgumentParser(description="T-06 veri hazırlama")
    p.add_argument("--kaynak", type=Path, required=True, help="ucus_imu_kayit.py çıktı klasörü (imu_kayit)")
    p.add_argument("--veri", type=Path, default=KOK / "training" / "veri")
    p.add_argument("--sinif-basina", type=int, default=60, help="test-seti/ sınıf başına en çok pencere")
    p.add_argument("--referans", type=int, default=16, help="test orijini başına referans pencere dosyası")
    args = p.parse_args()

    ts_dizin = KOK / "test-seti"
    if any((ts_dizin / k).exists() for k in ("ornekler", "orijinler", "etiketler.csv")):
        sys.exit("test-seti/ içinde önceki çıktı var; önce ornekler/, orijinler/, etiketler.csv kaldırılmalı.")

    # 1) kayıtları oku
    kayitlar = []
    for yol in sorted(args.kaynak.glob("*.npz")):
        ad = yol.stem
        sinif = sinif_bul(ad)
        if sinif is None:
            print(f"  atlandı (sınıf yok): {ad}")
            continue
        d = np.load(yol)
        fs = 1.0 / float(np.median(np.diff(d["t_s"])))
        if fs > 2000:
            print(f"  atlandı (profil 4 / 3.33 kHz): {ad}")
            continue
        kayitlar.append(dict(ad=ad, yol=yol, sinif=sinif, ts=zaman_damgasi(ad), fs=fs, drone=drone_bul(d, fs)))

    # 2) orijin eşlemesi
    for drone in sorted({k["drone"] for k in kayitlar}):
        sira = sorted((k for k in kayitlar if k["drone"] == drone), key=lambda k: k["ts"])
        orijin, bekleyen = None, []
        for k in sira:
            if k["sinif"] == "saglam":
                hedef = BIRLESIK.get((drone, k["ts"]))
                orijin = f"{drone}_{hedef}" if hedef else f"{drone}_{k['ts']}"
                k["orijin"], k["orijin_ucusu"] = orijin, hedef is None
                for b in bekleyen:            # önünde orijin olmayan bantlı uçuşlar
                    b["orijin"] = orijin
                bekleyen = []
            elif orijin is None:
                bekleyen.append(k)
            else:
                k["orijin"] = orijin
        for b in bekleyen:
            b["orijin"] = None
            print(f"  orijinsiz kaldı: {b['ad']}")

    # 3) test grubu: drone başına dört motoru içeren en son orijin
    test_orijinleri = set()
    for drone in sorted({k["drone"] for k in kayitlar}):
        gruplar = {}
        for k in kayitlar:
            if k["drone"] == drone and k.get("orijin"):
                gruplar.setdefault(k["orijin"], set()).add(k["sinif"])
        tam = sorted(o for o, s in gruplar.items() if {"m1_bant", "m2_bant", "m3_bant", "m4_bant"} <= s)
        if tam:
            test_orijinleri.add(tam[-1])
    print("Test orijinleri:", ", ".join(sorted(test_orijinleri)))

    # 4) pencereler
    H, P, V, FS, Y, DR, OR, KA, ROL, AY, T0 = ([] for _ in range(11))
    for k in kayitlar:
        if not k.get("orijin"):
            continue
        d = np.load(k["yol"])
        bas = pencereler(d, k["fs"])
        ham = d["ham"]
        pwm = np.clip(np.rint(d["pwm_yuzde"].astype(np.float64) * 655.35), 0, 65535).astype(np.uint16)
        vb = d["vbat_v"] if "vbat_v" in d.files else np.full(len(ham), np.nan, np.float32)
        yari = len(bas) // 2
        k["pencere"], k["referans"] = 0, 0
        for j, i in enumerate(bas):
            sl = slice(i, i + PENCERE)
            rol = "referans" if (k.get("orijin_ucusu") and j < yari) else "olcum"
            H.append(ham[sl])
            P.append(pwm[sl])
            V.append(np.float32(np.nanmean(vb[sl])) if np.isfinite(vb[sl]).any() else np.float32(np.nan))
            FS.append(k["fs"])
            Y.append(SINIFLAR.index(k["sinif"]))
            DR.append(k["drone"])
            OR.append(k["orijin"])
            KA.append(k["ad"])
            ROL.append(rol)
            AY.append("test" if k["orijin"] in test_orijinleri else "egitim")
            T0.append(float(d["t_s"][i]))
            k["pencere"] += rol == "olcum"
            k["referans"] += rol == "referans"
        k["ayrim"] = "test" if k["orijin"] in test_orijinleri else "egitim"
        k["vbat"] = float(np.nanmean(vb)) if np.isfinite(vb).any() else float("nan")

    args.veri.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.veri / "pencereler.npz", ham=np.array(H, np.int16), pwm=np.array(P, np.uint16),
                        vbat=np.array(V, np.float32), fs=np.array(FS, np.float32), sinif=np.array(Y, np.int8),
                        drone=np.array(DR), orijin=np.array(OR), kayit=np.array(KA), rol=np.array(ROL),
                        ayrim=np.array(AY), t0=np.array(T0, np.float32), siniflar=np.array(SINIFLAR))

    # 5) kayıt listesi
    with open(KOK / "training" / "kayitlar.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kayit", "drone_id", "sinif", "orijin_id", "ayrim", "fs_hz", "olcum_pencere",
                    "referans_pencere", "vbat_ort_v"])
        for k in sorted(kayitlar, key=lambda k: (k["drone"], k["ts"])):
            w.writerow([k["ad"], k["drone"], k["sinif"], k.get("orijin") or "", k.get("ayrim", ""),
                        f"{k['fs']:.1f}", k.get("pencere", 0), k.get("referans", 0),
                        "" if np.isnan(k.get("vbat", np.nan)) else f"{k['vbat']:.3f}"])

    # 6) test-seti/
    Y_, AY_, ROL_, OR_ = np.array(Y), np.array(AY), np.array(ROL), np.array(OR)
    secilen = []
    for c in range(len(SINIFLAR)):
        idx = np.flatnonzero((AY_ == "test") & (ROL_ == "olcum") & (Y_ == c))
        if len(idx) > args.sinif_basina:
            idx = idx[np.linspace(0, len(idx) - 1, args.sinif_basina).round().astype(int)]
        secilen += list(idx)
    (ts_dizin / "ornekler").mkdir(parents=True)
    baslik = "ax,ay,az,gx,gy,gz,pwm1,pwm2,pwm3,pwm4,vbat_mv"

    def pencere_yaz(yol, i):
        vbat_mv = 0 if np.isnan(V[i]) else int(round(V[i] * 1000))
        tablo = np.column_stack([H[i].astype(np.int32), P[i].astype(np.int32),
                                 np.full(PENCERE, vbat_mv, np.int32)])
        np.savetxt(yol, tablo, fmt="%d", delimiter=",", header=baslik, comments="")

    with open(ts_dizin / "etiketler.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["dosya_adi", "sinif", "orijin_id", "fs_hz"])
        for n, i in enumerate(secilen, 1):
            ad = f"ornek_{n:03d}.csv"
            pencere_yaz(ts_dizin / "ornekler" / ad, i)
            w.writerow([ad, SINIFLAR[Y[i]], OR[i], f"{FS[i]:.1f}"])
    with open(ts_dizin / "orijinler.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["orijin_id", "drone_id", "fs_hz", "referans_sayisi"])
        for o in sorted(test_orijinleri):
            idx = np.flatnonzero((OR_ == o) & (ROL_ == "referans"))
            if len(idx) > args.referans:
                idx = idx[np.linspace(0, len(idx) - 1, args.referans).round().astype(int)]
            (ts_dizin / "orijinler" / o).mkdir(parents=True)
            for n, i in enumerate(idx, 1):
                pencere_yaz(ts_dizin / "orijinler" / o / f"r_{n:02d}.csv", i)
            w.writerow([o, DR[idx[0]], f"{FS[idx[0]]:.1f}", len(idx)])

    # 7) özet
    print(f"\nPencere: {len(H)} (ölçüm {int((ROL_ == 'olcum').sum())}, referans {int((ROL_ == 'referans').sum())})")
    print(f"{'ayrım':7s} {'drone':7s} " + " ".join(f"{s:>9s}" for s in SINIFLAR) + "   (ölçüm pencere / uçuş)")
    for ay in ("egitim", "test"):
        for drone in sorted(set(DR)):
            hucre = []
            for c, s in enumerate(SINIFLAR):
                m = (AY_ == ay) & (np.array(DR) == drone) & (Y_ == c) & (ROL_ == "olcum")
                ucus = len({KA[i] for i in np.flatnonzero(m)})
                hucre.append(f"{int(m.sum()):>5d}/{ucus:<3d}")
            print(f"{ay:7s} {drone:7s} " + " ".join(f"{h:>9s}" for h in hucre))
    print(f"test-seti/: {len(secilen)} örnek, {len(test_orijinleri)} orijin")


if __name__ == "__main__":
    main()
