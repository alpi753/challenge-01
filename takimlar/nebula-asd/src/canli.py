"""
Canlı sağlık kontrolü (demo): O1, TAFO dronun Wi-Fi ağına bağlıyken IMU akışını dinler ve her ~0,3 s'de
son 1024 örneklik pencere için karar verir (saglam / m1_bant .. m4_bant).

Akış (dron firmware'i, edge-ai dalı; uçuşa yük bindirmez, oturum kilidi almaz):
  [A0 07 A7]     -> 'IS' paketleri: ham IMU (LSM6DSL FIFO, 6 x int16) + motor PWM
  [A0 06 00 A6]  -> 'TF' telemetri (50 Hz): pil gerilimi
Eğitim verisi IMU profili 0 (uçuş ayarı) ile toplandı; dron açılışta profil 1'dedir. --profil-ayarla
(cflib gerekir) ya da PC'den 'ucus_imu_kayit.py --sadece-ayarla --profil 0' ile önce profil 0 yapılmalıdır.

İki aşama:
  1) Orijin: dron sağlıklı (bantsız) hâlde hover yaparken
        python3 src/canli.py --orijin-kaydet
     N geçerli pencere toplanır ve orijinler/<drone_id>.npz olarak saklanır.
  2) İzleme: aynı pervane/motor takımıyla, istenirse bir pervaneye bant takılıp
        python3 src/canli.py
     Her pencere için tahmin ve son 5 pencerenin çoğunluk kararı yazılır.

Dron kimliği bağlı Wi-Fi adından (ASD-Havacilik-Tafo-...-XXXXXX) okunur; okunamazsa --drone-id verin.
Model: model/cnn.onnx omurgası (TIDL artefaktı varsa C7x'te, yoksa CPU), baş numpy (src/cnn_cikarim.py).
"""

import argparse
import re
import socket
import struct
import subprocess
import sys
import time
from collections import Counter, deque
from datetime import datetime
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
from onisleme import PENCERE, orijine_gore, oznitelikler  # noqa: E402

DRONE_PORT = 2390
VARSAYILAN_IP = "192.168.43.42"
ABONE_PAKETI = bytes([0xA0, 0x07, 0xA7])
IZLE_PAKETI = bytes([0xA0, 0x06, 0x00, 0xA6])
ABONE_PERIYOT_S = 1.0
BASLIK = struct.Struct("<2sBBHIII4HBB")      # 'IS' v1 (tafo_imu_stream.c)
TEL_BASLIK = struct.Struct("<2sBBHI")        # 'TF' v1 (tafo_telemetry.c); vbat 21. alan
BAYRAK_BASLANGIC = 0x04
NO_MASK = 0x7FFFFFFF
SSID_DESEN = re.compile(r"ASD-Havacilik-Tafo-.*-([0-9A-Fa-f]{6})$")

ACIK_PWM = 35.0      # % (4 motor ortalaması) - eğitimdeki uçuş eşiği (training/veri_hazirla.py)
BAS_KES_S = 2.0      # motorlar açıldıktan sonra atılan süre (kalkış geçişi)
ADIM = PENCERE // 4  # yeni karar aralığı (örnek); eğitimde pencere adımı 512
SIFIR = {"SAGLAM": "\033[92m", "ARIZA": "\033[91m", "SON": "\033[0m"}


# --------------------------------------------------------------------------- yardımcılar

def wifi_ssid():
    adaylar = []
    for k in (["iwgetid", "-r"], ["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"],
              ["netsh", "wlan", "show", "interfaces"]):
        try:
            cikti = subprocess.run(k, capture_output=True, timeout=5).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError):
            continue
        for satir in cikti.splitlines():
            satir = satir.strip()
            m = re.match(r"^SSID\s*:\s*(.+)$", satir)
            if m:
                adaylar.append(m.group(1).strip())
            elif satir.startswith("yes:"):
                adaylar.append(satir[4:].strip())
            elif k[0] == "iwgetid" and satir:
                adaylar.append(satir)
    for a in adaylar:
        m = SSID_DESEN.match(a)
        if m:
            return a, m.group(1).upper()
    return (adaylar[0] if adaylar else None), None


def profil_ayarla(ip, profil=0):
    try:
        import cflib.crtp
        from cflib.crazyflie import Crazyflie
        from cflib.crazyflie.syncCrazyflie import SyncCrazyflie
    except ImportError:
        print("HATA: cflib yok. Profili PC'den 'ucus_imu_kayit.py --sadece-ayarla --profil 0' ile ayarlayın.")
        return False
    cflib.crtp.init_drivers()
    try:
        with SyncCrazyflie(f"udp://{ip}", cf=Crazyflie(rw_cache=str(KOK / "model" / ".cflib"))) as scf:
            scf.cf.param.set_value("imuStr.enable", "1")
            scf.cf.param.set_value("imuStr.profile", str(profil))
            time.sleep(0.5)
            ok = str(scf.cf.param.get_value("imuStr.profile")) == str(profil)
    except Exception as e:
        print(f"HATA: profil ayarlanamadı ({e}).")
        return False
    print(f"imuStr.profile = {profil}" + ("" if ok else " (doğrulanamadı)"))
    return ok


class Akis:
    """IS/TF paketlerini çözer; ardışık örnekleri halka tamponda tutar, örnekleme hızını ölçer."""

    def __init__(self, uzunluk=PENCERE * 4, adim=ADIM):
        self.adim = adim
        self.ham = deque(maxlen=uzunluk)
        self.pwm = deque(maxlen=uzunluk)
        self.beklenen = None
        self.zaman = deque(maxlen=400)      # (ilk örnek no, t_us) - fs tahmini
        self.odr_nominal = None
        self.profil = None
        self.vbat = None
        self.yeni = 0
        self.kesinti = 0
        self.acik_bas = None                # motorların açıldığı an (monotonic)
        self.pwm_son = 0.0                  # son paketin 4 motor ortalaması (%)
        self.acik_esik = ACIK_PWM

    def tf(self, v):
        if len(v) < TEL_BASLIK.size:
            return
        _, surum, n, _, _ = TEL_BASLIK.unpack_from(v)
        if surum == 1 and n >= 22 and len(v) == TEL_BASLIK.size + 4 * n:
            self.vbat = struct.unpack_from("<f", v, TEL_BASLIK.size + 4 * 21)[0]

    def is_(self, v):
        if len(v) < BASLIK.size or v[:2] != b"IS":
            return
        _, surum, bayrak, odr, _, ilk_no, t_us, p1, p2, p3, p4, n, prof = BASLIK.unpack_from(v)
        if surum != 1 or len(v) != BASLIK.size + 12 * n:
            return
        if (bayrak & BAYRAK_BASLANGIC) or (self.beklenen is not None and ilk_no != self.beklenen):
            self.ham.clear(); self.pwm.clear(); self.zaman.clear()        # kesinti: pencere ardışık olmalı
            self.kesinti += 1; self.yeni = 0
        self.beklenen = (ilk_no + n) & NO_MASK
        self.odr_nominal, self.profil = odr, prof
        self.zaman.append((ilk_no, t_us))
        ornek = np.frombuffer(v, dtype="<i2", count=6 * n, offset=BASLIK.size).reshape(n, 6)
        self.ham.extend(ornek)
        self.pwm.extend([(p1, p2, p3, p4)] * n)
        self.yeni += n
        self.pwm_son = (p1 + p2 + p3 + p4) / 4 * 100.0 / 65535.0
        acik = self.pwm_son > self.acik_esik
        if acik and self.acik_bas is None:
            self.acik_bas = time.monotonic()
        elif not acik:
            self.acik_bas = None

    def fs(self):
        if len(self.zaman) >= 20:
            no = np.array([z[0] for z in self.zaman], np.float64)
            t = np.unwrap(np.array([z[1] for z in self.zaman], np.float64), period=2.0 ** 32)
            egim = np.polyfit(no - no[0], t - t[0], 1)[0]                # us / örnek
            if egim > 0:
                return 1e6 / egim
        return float(self.odr_nominal or 1666)

    def pencere(self):
        """Hazırsa (ham, pwm, vbat, fs), değilse None."""
        if len(self.ham) < PENCERE or self.yeni < self.adim:
            return None
        if self.acik_bas is None or time.monotonic() - self.acik_bas < BAS_KES_S:
            return None
        self.yeni = 0
        ham = np.array(list(self.ham)[-PENCERE:], np.int64)
        pwm = np.array(list(self.pwm)[-PENCERE:], np.int64)
        return ham, pwm, (self.vbat or 3.5), self.fs()


# --------------------------------------------------------------------------- ana döngü

def calis(args):
    ssid, kimlik = wifi_ssid()
    kimlik = args.drone_id or kimlik
    if not kimlik:
        sys.exit(f"Dron kimliği bulunamadı (Wi-Fi: {ssid}). O1 dronun ağına bağlı mı? Gerekirse --drone-id verin.")
    print(f"Dron: {kimlik}  (Wi-Fi: {ssid})")
    if args.profil_ayarla and not profil_ayarla(args.ip, 0):
        sys.exit(1)

    orijin_yolu = args.orijinler / f"{kimlik}.npz"
    model = ref_ozn = ref_spek = None
    if not args.orijin_kaydet:
        if not orijin_yolu.exists():
            sys.exit(f"{orijin_yolu} yok. Önce sağlıklı hover ile: python3 src/canli.py --orijin-kaydet")
        from cnn_cikarim import CNN
        model = CNN(KOK / "model")
        siniflar = model.ayar["siniflar"]
        o = np.load(orijin_yolu)
        pen = [(o["ham"][i], o["pwm"][i], float(o["vbat"][i]), float(o["fs"][i])) for i in range(len(o["ham"]))]
        ref_ozn = np.array([oznitelikler(h, p, b, f) for h, p, b, f in pen])
        ref_spek = model.referans([(h, p, b) for h, p, b, _ in pen], float(np.mean(o["fs"])))
        print(f"Orijin: {orijin_yolu} ({len(pen)} pencere, kayıt {o['zaman']}). "
              f"Çıkarım: {'TIDL (C7x)' if model.tidl else 'CPU'}")

    sok = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sok.bind(("", 0))
    sok.settimeout(0.05)
    drone = (args.ip, DRONE_PORT)
    akis = Akis(adim=PENCERE // 2 if args.orijin_kaydet else ADIM)   # orijinde eğitimdeki gibi %50 örtüşme
    akis.acik_esik = args.acik_pwm
    toplanan, son_kararlar = [], deque(maxlen=args.oylama)
    log = None
    if args.log and not args.orijin_kaydet:
        args.log.parent.mkdir(parents=True, exist_ok=True)
        log = open(args.log, "a", encoding="utf-8")
        log.write("zaman,drone_id,tahmin,olasilik,cogunluk,gecikme_ms,fs_hz,vbat_v\n")
    print("Kalkış yapın; motorlar açıldıktan 2 s sonra değerlendirme başlar. Çıkış: Ctrl+C\n")

    son_abone = son_durum = 0.0
    paket = 0
    try:
        while True:
            simdi = time.monotonic()
            if simdi - son_abone >= ABONE_PERIYOT_S:
                try:
                    sok.sendto(ABONE_PAKETI, drone)
                    sok.sendto(IZLE_PAKETI, drone)
                except OSError as e:
                    print(f"  gönderim hatası: {e} (Wi-Fi bağlı mı?)")
                son_abone = simdi
            try:
                v, kaynak = sok.recvfrom(4096)
            except (socket.timeout, OSError):
                v = None
            if v and kaynak[0] == args.ip:
                if v[:2] == b"IS":
                    akis.is_(v); paket += 1
                elif v[:2] == b"TF":
                    akis.tf(v)
            if simdi - son_durum >= 3.0:
                if paket == 0:
                    print("  IMU paketi gelmiyor: dron açık mı, O1 dronun Wi-Fi'sinde mi, edge-ai firmware yüklü mü?")
                elif akis.profil not in (0, None):
                    print(f"  UYARI: IMU profili {akis.profil}; model profil 0 ile eğitildi (--profil-ayarla).")
                elif akis.acik_bas is None:
                    print(f"  bekleniyor: motor PWM ort. %{akis.pwm_son:.0f} (eşik %{akis.acik_esik:.0f})  "
                          f"pil {akis.vbat or 0:.2f} V")
                son_durum, paket = simdi, 0

            p = akis.pencere()
            if p is None:
                continue
            ham, pwm, vbat, fs = p
            if args.orijin_kaydet:
                toplanan.append(p)
                print(f"  orijin penceresi {len(toplanan)}/{args.orijin_pencere}  fs {fs:.0f} Hz  pil {vbat:.2f} V")
                if len(toplanan) >= args.orijin_pencere:
                    break
                continue

            t0 = time.perf_counter()
            xr = orijine_gore(oznitelikler(ham, pwm, vbat, fs), ref_ozn)
            lg = model.logits(model.girisler(ham, fs, ref_spek, xr))[0]
            gecikme = (time.perf_counter() - t0) * 1000.0
            olas = np.exp(lg - lg.max()); olas /= olas.sum()
            k = int(np.argmax(olas))
            son_kararlar.append(k)
            cogunluk, sayi = Counter(son_kararlar).most_common(1)[0]
            ad, cad = siniflar[k], siniflar[cogunluk]
            renk = SIFIR["SAGLAM"] if cogunluk == 0 else SIFIR["ARIZA"]
            olasilik = "  ".join(f"{s}:{o:4.2f}" for s, o in zip(siniflar, olas))
            print(f"{datetime.now():%H:%M:%S}  {ad:8s} ({olas[k]:.2f})  | {olasilik} | "
                  f"{renk}KARAR: {cad.upper()} ({sayi}/{len(son_kararlar)}){SIFIR['SON']}  "
                  f"{gecikme:.1f} ms  {fs:.0f} Hz  {vbat:.2f} V", flush=True)
            if log:
                log.write(f"{datetime.now().isoformat(timespec='milliseconds')},{kimlik},{ad},{olas[k]:.3f},"
                          f"{cad},{gecikme:.2f},{fs:.1f},{vbat:.3f}\n")
                log.flush()
    except KeyboardInterrupt:
        print("\nDurduruldu.")
    finally:
        if log:
            log.close()

    if args.orijin_kaydet:
        if len(toplanan) < 4:
            sys.exit(f"Yetersiz orijin penceresi ({len(toplanan)}); en az 4 gerekir, kaydedilmedi.")
        args.orijinler.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(orijin_yolu, ham=np.array([t[0] for t in toplanan], np.int16),
                            pwm=np.array([t[1] for t in toplanan], np.uint16),
                            vbat=np.array([t[2] for t in toplanan], np.float32),
                            fs=np.array([t[3] for t in toplanan], np.float32),
                            zaman=datetime.now().isoformat(timespec="seconds"), drone_id=kimlik)
        print(f"Orijin kaydedildi: {orijin_yolu} ({len(toplanan)} pencere)")


def main():
    a = argparse.ArgumentParser(description="TAFO canlı motor/pervane sağlık kontrolü")
    a.add_argument("--ip", default=VARSAYILAN_IP)
    a.add_argument("--orijin-kaydet", action="store_true", help="sağlıklı hover'dan orijin referansı kaydet")
    a.add_argument("--orijin-pencere", type=int, default=16, help="orijin için toplanacak pencere sayısı")
    a.add_argument("--orijinler", type=Path, default=KOK / "orijinler", help="orijin dosyalarının klasörü")
    a.add_argument("--drone-id", help="Wi-Fi adı okunamazsa dron kimliği (6 hane)")
    a.add_argument("--oylama", type=int, default=5, help="çoğunluk kararı için son pencere sayısı")
    a.add_argument("--profil-ayarla", action="store_true", help="cflib ile IMU profilini 0 yap (eğitimdeki ayar)")
    a.add_argument("--acik-pwm", type=float, default=ACIK_PWM,
                   help="uçuş sayılan 4 motor ortalama PWM eşiği, %% (eğitimde 35)")
    a.add_argument("--log", type=Path, help="kararları CSV'ye ekle (ör. canli_log.csv)")
    calis(a.parse_args())


if __name__ == "__main__":
    main()
