#!/usr/bin/env python3
"""Etiketli IMU kaydı al (T-04, G-10/G-12). O1'de çalışır.

Uçuşta drone kumanda/mobil uygulama ile uçar; tezgahta motorları PC'deki motorPowerSet
betikleri sürer. Bu araç yalnız dinler ve yazar.
Çıktı (repo dışında, varsayılan ~/nebula-kayitlar):
    <kayit_id>/imu.csv    ornek_no,t_s,ax,ay,az,gx,gy,gz,pwm1,pwm2,pwm3,pwm4  (ham LSB)
    <kayit_id>/kayit.json etiket + kalite özeti

Örnek:
    python3 training/kayit_araclari/kaydet.py --sinif m3_bant --sure 60            (uçuş)
    python3 training/kayit_araclari/kaydet.py --sinif saglam --duzenek stand --gaz 60
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

TAKIM = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TAKIM / "src"))
from alici import DRONE_IP, DRONE_PORT, IMU_ADI, ImuAlici, olcek  # noqa: E402

SINIFLAR_DOSYASI = TAKIM / "test-seti" / "siniflar.txt"   # tek kaynak (K-05)


def siniflari_oku() -> list[str]:
    satirlar = SINIFLAR_DOSYASI.read_text(encoding="utf-8").splitlines()
    return [s.strip() for s in satirlar if s.strip() and not s.startswith("#")]


def main() -> int:
    siniflar = siniflari_oku()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sinif", required=True, choices=siniflar)
    ap.add_argument("--duzenek", default="ucus", choices=["ucus", "stand"])  # G-14: veri ucustan
    ap.add_argument("--gaz", type=int, default=None, help="tezgahta motorPowerSet yüzdesi (uçuşta boş)")
    ap.add_argument("--sure", type=float, default=60.0)
    ap.add_argument("--montaj", default="v2-stand-a", help="stand/montaj kimliği (K-08 notu)")
    ap.add_argument("--drone-id", default="", help="SSID son 6 hane, örn. 5BD095")
    ap.add_argument("--not", dest="aciklama", default="")
    ap.add_argument("--drone", default=DRONE_IP)
    ap.add_argument("--port", type=int, default=DRONE_PORT)
    ap.add_argument("--cikti", type=Path, default=Path.home() / "nebula-kayitlar")
    a = ap.parse_args()

    baslangic = datetime.now()
    kayit_id = f"{baslangic:%Y%m%d_%H%M%S}_{a.sinif}"
    klasor = a.cikti / kayit_id
    klasor.mkdir(parents=True, exist_ok=False)

    al = ImuAlici(a.drone, a.port)
    odr = None
    profil = None
    no0 = None
    hata = ""
    print(f"Kayıt: {kayit_id}  ({a.sure:.0f} sn). Ctrl+C erken bitirir.")
    with open(klasor / "imu.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ornek_no", "t_s", "ax", "ay", "az", "gx", "gy", "gz", "pwm1", "pwm2", "pwm3", "pwm4"])
        try:
            for p in al.paketler(a.sure):
                if odr is None:
                    odr, profil = p.odr_hz, p.profil
                elif p.odr_hz != odr or p.profil != profil:
                    hata = f"IMU ayarı kayıt ortasında değişti (profil {profil} -> {p.profil}, ODR {odr} -> {p.odr_hz})"
                    break
                if no0 is None:
                    no0 = p.ilk_no
                for i, o in enumerate(p.ornekler):
                    no = p.ilk_no + i
                    w.writerow([no, f"{(no - no0) / odr:.6f}", *o, *p.pwm])
        except TimeoutError as e:
            hata = str(e)
        except KeyboardInterrupt:
            hata = "kullanıcı erken bitirdi"
        finally:
            al.kapat()

    s = al.ist
    fs = s.fs_gercek()
    sinif = a.sinif
    motor, ariza = (None, "yok") if sinif == "saglam" else (int(sinif[1]), sinif.split("_", 1)[1])
    bilgi = {
        "kayit_id": kayit_id,
        "sinif": sinif,
        "motor": motor,
        "ariza": ariza,
        "duzenek": a.duzenek,
        "gaz_yuzde": a.gaz,
        "odr_hz": odr,
        "imu_profili": profil,
        "fs_gercek_hz": None if fs is None else round(fs, 2),
        "imu": None if profil is None else IMU_ADI.get(profil & 0xF0, "?"),
        "imu_ayari": None if profil is None else f"profil {profil & 0x0F} (firmware imuStr.profile, K-11/K-12)",
        "olcek": None if profil is None else olcek(profil),
        "eksen": "IMU cip ekseni (govdeye cevirme egitimde)",
        "drone_id": a.drone_id,
        "montaj": a.montaj,
        "tarih": baslangic.isoformat(timespec="seconds"),
        "sure_s": None if not s.ornek or not odr else round((s.ornek + s.kayip_ornek) / odr, 2),
        "ornek": s.ornek,
        "kayip_ornek": s.kayip_ornek,
        "kayip_orani": round(s.kayip_orani, 5),
        "fifo_tasma": s.fifo_tasma,
        "halka_tasma": s.halka_tasma,
        "akis_parcasi": s.parca,
        "not": a.aciklama,
        "hata": hata,
    }
    (klasor / "kayit.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({k: bilgi[k] for k in ("ornek", "kayip_orani", "fs_gercek_hz", "akis_parcasi", "hata")},
                     ensure_ascii=False))
    sorun = []
    if s.kayip_orani >= 0.01:
        sorun.append("kayıp ≥ %1 (G-10)")
    if s.parca > 1:
        sorun.append("akış kayıt sırasında yeniden başladı (tezgah modu düştü mü?)")
    if hata:
        sorun.append(hata)
    if s.ornek == 0:
        sorun.append("hiç örnek yok")
    if sorun:
        print("UYARI: " + "; ".join(sorun) + " -> bu kaydı eğitimde kullanmayın ya da tekrarlayın.")
        return 1
    print(f"Tamam: {klasor}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
