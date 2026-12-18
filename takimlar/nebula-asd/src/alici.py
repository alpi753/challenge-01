#!/usr/bin/env python3
"""Tafo mini ham IMU akışı alıcısı (O1 tarafı).

Tasarım: docs/spec/03-tasarim.md "IMU akışı", paket v1. Yalnız Python standart kütüphanesi.

Drone Wi-Fi erişim noktasıdır (192.168.43.42, UDP 2390). Alıcı her saniye
[0xA0, 0x07, cksum] abonelik paketini gönderir; drone paketleri aynı porta yollar.
Akış yalnız tezgah modunda gelir (motorPowerSet açık ya da motorlar duruyor).

Hızlı deneme (O1 drone ağına bağlıyken):
    python3 src/alici.py --sure 10
"""
from __future__ import annotations

import argparse
import socket
import struct
import sys
import time
from dataclasses import dataclass, field

DRONE_IP = "192.168.43.42"
DRONE_PORT = 2390
ABONE_PAKETI = bytes([0xA0, 0x07, (0xA0 + 0x07) & 0xFF])  # CRTP port 0x0A ch0, cmd 0x07, cksum
ABONE_PERIYOT_S = 1.0

BASLIK = struct.Struct("<2sBBHIII4HBB")  # 28 bayt
assert BASLIK.size == 28
ORNEK_BOYU = 12
SURUM = 1

BAYRAK_FIFO_TASMA = 0x01
BAYRAK_HALKA_TASMA = 0x02
BAYRAK_BASLANGIC = 0x04

# Paket [27]: üst 4 bit IMU (0 LSM6DSL = Tafo V2, 1 MPU6050 = Tafo V1), alt 4 bit profil
IMU_ADI = {0x00: "LSM6DSL", 0x10: "MPU6050"}
OLCEK = {0x00: {"ivme_g_lsb": 0.000488, "jiro_dps_lsb": 0.070},     # ±16 g, ±2000 dps
         0x10: {"ivme_g_lsb": 0.000488, "jiro_dps_lsb": 1 / 16.4}}


def olcek(profil: int) -> dict:
    return OLCEK.get(profil & 0xF0, OLCEK[0x00])
NO_MASKE = 0x7FFFFFFF


@dataclass
class Paket:
    bayrak: int
    odr_hz: int
    sira: int
    ilk_no: int
    t_us: int
    pwm: tuple
    ornekler: list  # [(ax, ay, az, gx, gy, gz), ...] ham LSB, IMU (çip) ekseni
    profil: int = 1  # üst 4 bit IMU, alt 4 bit filtre profili (firmware imuStr.profile, K-11/K-12)


def ayristir(veri: bytes) -> Paket | None:
    if len(veri) < BASLIK.size:
        return None
    sihir, surum, bayrak, odr, sira, ilk_no, t_us, p1, p2, p3, p4, n, profil = BASLIK.unpack_from(veri)
    if sihir != b"IS" or surum != SURUM or len(veri) != BASLIK.size + n * ORNEK_BOYU:
        return None
    ornekler = list(struct.iter_unpack("<6h", veri[BASLIK.size:]))
    return Paket(bayrak, odr, sira, ilk_no, t_us, (p1, p2, p3, p4), ornekler, profil)


@dataclass
class Istatistik:
    paket: int = 0
    gecersiz: int = 0
    ornek: int = 0
    kayip_ornek: int = 0
    sirasiz: int = 0
    fifo_tasma: int = 0
    halka_tasma: int = 0
    parca: int = 0              # akış (yeniden) başlangıcı sayısı
    _beklenen: int | None = None
    _zaman: list = field(default_factory=list)   # (ornek_no, t_us açılmış)
    _t_onceki: int | None = None
    _t_ek: int = 0

    def isle(self, p: Paket) -> int:
        """Paketi sayar; paketten önceki kayıp örnek sayısını döndürür."""
        self.paket += 1
        n = len(p.ornekler)
        self.ornek += n
        self.fifo_tasma += bool(p.bayrak & BAYRAK_FIFO_TASMA)
        self.halka_tasma += bool(p.bayrak & BAYRAK_HALKA_TASMA)
        bosluk = 0
        if p.bayrak & BAYRAK_BASLANGIC or self._beklenen is None:
            self.parca += 1
            self._zaman.clear()
        elif p.ilk_no != self._beklenen:
            fark = (p.ilk_no - self._beklenen) & NO_MASKE
            if fark < (1 << 30):
                bosluk = fark
                self.kayip_ornek += fark
            else:
                self.sirasiz += 1
                return 0
        self._beklenen = (p.ilk_no + n) & NO_MASKE
        # µs sayacı 32 bitte ~71 dk'da döner
        if self._t_onceki is not None and p.t_us < self._t_onceki - (1 << 31):
            self._t_ek += 1 << 32
        self._t_onceki = p.t_us
        self._zaman.append((p.ilk_no, p.t_us + self._t_ek))
        return bosluk

    @property
    def kayip_orani(self) -> float:
        toplam = self.ornek + self.kayip_ornek
        return self.kayip_ornek / toplam if toplam else 0.0

    def fs_gercek(self) -> float | None:
        """Son akış parçasında (örnek no, µs) doğrusuna uydurulan örnekleme hızı."""
        z = self._zaman
        if len(z) < 20:
            return None
        n = len(z)
        mx = sum(a for a, _ in z) / n
        my = sum(b for _, b in z) / n
        sxx = sum((a - mx) ** 2 for a, _ in z)
        sxy = sum((a - mx) * (b - my) for a, b in z)
        if sxx == 0 or sxy <= 0:
            return None
        return 1e6 / (sxy / sxx)


class ImuAlici:
    def __init__(self, drone_ip: str = DRONE_IP, drone_port: int = DRONE_PORT,
                 yerel_port: int = 0, zaman_asimi: float = 0.2):
        self.hedef = (drone_ip, drone_port)
        self.sok = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sok.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
        self.sok.bind(("", yerel_port))
        self.sok.settimeout(zaman_asimi)
        self.ist = Istatistik()
        self._son_abone = 0.0
        self.son_veri = time.monotonic()

    def abone_ol(self) -> None:
        self.sok.sendto(ABONE_PAKETI, self.hedef)
        self._son_abone = time.monotonic()

    def paketler(self, sure_s: float | None = None, sessizlik_s: float = 5.0):
        """Paketleri üretir. sure_s dolunca ya da sessizlik_s boyunca veri gelmezse biter."""
        bitis = None if sure_s is None else time.monotonic() + sure_s
        self.abone_ol()
        while bitis is None or time.monotonic() < bitis:
            if time.monotonic() - self._son_abone >= ABONE_PERIYOT_S:
                self.abone_ol()
            try:
                veri, kaynak = self.sok.recvfrom(2048)
            except socket.timeout:
                if time.monotonic() - self.son_veri > sessizlik_s:
                    raise TimeoutError(
                        f"{sessizlik_s:.0f} sn akış yok. O1 drone Wi-Fi'ına bağlı mı? "
                        "Tezgah modu açık mı (motorPowerSet.enable=1 ya da motorlar duruyor)? "
                        "imuStr.enable=1 mi?")
                continue
            if kaynak[0] != self.hedef[0]:
                continue
            p = ayristir(veri)
            if p is None:
                self.ist.gecersiz += 1
                continue
            self.son_veri = time.monotonic()
            self.ist.isle(p)
            yield p

    def kapat(self) -> None:
        self.sok.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="IMU akışını al, saniyelik özet yaz (kayıt yapmaz).")
    ap.add_argument("--drone", default=DRONE_IP)
    ap.add_argument("--port", type=int, default=DRONE_PORT)
    ap.add_argument("--sure", type=float, default=10.0, help="saniye")
    a = ap.parse_args()

    al = ImuAlici(a.drone, a.port)
    toplam = [0.0] * 6
    adet = 0
    son_yaz = time.monotonic()
    son_ornek = 0
    son_pwm = (0, 0, 0, 0)
    son_profil = 0
    try:
        for p in al.paketler(a.sure):
            son_pwm = p.pwm
            son_profil = p.profil
            for o in p.ornekler:
                for i in range(6):
                    toplam[i] += o[i]
            adet += len(p.ornekler)
            if time.monotonic() - son_yaz >= 1.0 and adet:
                o = olcek(son_profil)
                ort = [toplam[i] / adet * (o["ivme_g_lsb"] if i < 3 else o["jiro_dps_lsb"]) for i in range(6)]
                hiz = (al.ist.ornek - son_ornek) / (time.monotonic() - son_yaz)
                print(f"{hiz:7.0f} örn/s  kayıp %{al.ist.kayip_orani * 100:5.2f}  "
                      f"ivme[g] {ort[0]:+.3f} {ort[1]:+.3f} {ort[2]:+.3f}  "
                      f"jiro[dps] {ort[3]:+6.1f} {ort[4]:+6.1f} {ort[5]:+6.1f}  pwm {son_pwm}")
                toplam = [0.0] * 6
                adet = 0
                son_ornek = al.ist.ornek
                son_yaz = time.monotonic()
    except TimeoutError as e:
        print(f"HATA: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        pass
    finally:
        al.kapat()
    s = al.ist
    fs = s.fs_gercek()
    print(f"\nÖzet: {s.paket} paket, {s.ornek} örnek, kayıp {s.kayip_ornek} (%{s.kayip_orani * 100:.2f}), "
          f"FIFO taşması {s.fifo_tasma}, halka taşması {s.halka_tasma}, sırasız {s.sirasiz}, "
          f"geçersiz {s.gecersiz}, akış parçası {s.parca}, fs_gerçek "
          f"{'?' if fs is None else f'{fs:.1f} Hz'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
