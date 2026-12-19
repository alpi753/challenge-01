"""
Değerlendirme (T-10): test-seti/ üzerinde modeli çalıştırır, sonuc.json yazar (olcum/README.md biçimi).

Her örnek kendi orijininin referans pencerelerine göre değerlendirilir (K-14, K-16):
  test-seti/orijinler.csv, test-seti/orijinler/<orijin_id>/r_NN.csv  -> orijin öznitelik referansı
  test-seti/etiketler.csv (dosya_adi, sinif, orijin_id, fs_hz), test-seti/ornekler/*.csv

Ana metrik: pencere düzeyinde macro-F1 (K-04). Ana model model/cnn.onnx (K-18; model/tidl/ artefaktı varsa
TIDL'de), yoksa model/baseline.json'daki seçili model. Baseline'ların macro-F1 ve yanlış alarm oranı ek_metrikler'de.
onnxruntime gerekir (referans ortamda TIDL destekli sürümü hazır). Gecikme: pencere başına ön işleme + çıkarım
(dosya okuma hariç). Yalnız numpy gerekir.

Kullanım: python3 src/degerlendir.py --test-seti test-seti --model model --sonuc sonuc.json
"""

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from onisleme import orijine_gore, oznitelikler  # noqa: E402
from tahmin import VBAT_VARSAYILAN, tahmin  # noqa: E402


def pencere_oku(yol):
    t = np.loadtxt(yol, delimiter=",", skiprows=1, dtype=np.int64)
    vbat = t[:, 10].mean() / 1000.0
    return t[:, :6], t[:, 6:10], (vbat if vbat > 0 else VBAT_VARSAYILAN)


def macro_f1(y, p, n):
    f1 = []
    for c in range(n):
        tp = np.sum((p == c) & (y == c))
        fp = np.sum((p == c) & (y != c))
        fn = np.sum((p != c) & (y == c))
        f1.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return float(np.mean(f1))


def metrikler(y, p, n):
    ariza = (y > 0) & (p > 0)
    return {"macro_f1": macro_f1(y, p, n),
            "accuracy": float(np.mean(y == p)),
            "ariza_var_yok_accuracy": float(np.mean((y > 0) == (p > 0))),
            "yanlis_alarm_orani": float(np.sum((p > 0) & (y == 0)) / max(1, np.sum(y == 0))),
            "motor_yerellestirme": float(np.mean(y[ariza] == p[ariza])) if ariza.any() else 0.0}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--test-seti", type=Path, required=True)
    a.add_argument("--model", type=Path, required=True)
    a.add_argument("--sonuc", type=Path, required=True)
    args = a.parse_args()

    ts = args.test_seti
    siniflar = [s.strip() for s in (ts / "siniflar.txt").read_text(encoding="utf-8").split() if s.strip()]
    model = json.loads((args.model / "baseline.json").read_text(encoding="utf-8"))
    assert model["siniflar"] == siniflar, "model ve test-seti/siniflar.txt sınıf sırası farklı"
    adlar = ["kural", "agac", "lojistik"]
    # Ana model: model/cnn.onnx varsa CNN (K-18; TIDL artefaktı varsa hızlandırıcıda), yoksa baseline'ın seçilisi
    cnn = None
    if (args.model / "cnn.onnx").exists():
        from cnn_cikarim import CNN
        cnn = CNN(args.model)
        assert cnn.ayar["siniflar"] == siniflar
    ana_ad = "cnn" if cnn else model["secili"]

    # orijin referansları
    referans, ref_spektrum = {}, {}
    with open(ts / "orijinler.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            fs = float(r["fs_hz"])
            pencereler = [pencere_oku(yol) for yol in sorted((ts / "orijinler" / r["orijin_id"]).glob("*.csv"))]
            referans[r["orijin_id"]] = np.array([oznitelikler(h, p, b, fs) for h, p, b in pencereler])
            if cnn:
                ref_spektrum[r["orijin_id"]] = cnn.referans(pencereler, fs)

    y, P, sure, satirlar = [], {a: [] for a in adlar}, [], []
    with open(ts / "etiketler.csv", encoding="utf-8") as f:
        etiketler = list(csv.DictReader(f))
    for r in etiketler:
        ham, pwm, vbat = pencere_oku(ts / "ornekler" / r["dosya_adi"])
        fs = float(r["fs_hz"])
        t0 = time.perf_counter()
        xr = orijine_gore(oznitelikler(ham, pwm, vbat, fs), referans[r["orijin_id"]])
        if cnn:
            secili = cnn.tahmin(cnn.girisler(ham, fs, ref_spektrum[r["orijin_id"]], xr))
        else:
            secili = int(tahmin(model, xr)[0])
        sure.append((time.perf_counter() - t0) * 1000.0)
        y.append(siniflar.index(r["sinif"]))
        P.setdefault("_ana", []).append(secili)
        for a in adlar:
            P[a].append(int(tahmin(model, xr, a)[0]))
        satirlar.append([r["dosya_adi"], r["sinif"], siniflar[secili]] + [siniflar[P[a][-1]] for a in adlar]
                        + [r["orijin_id"]])

    y, sure = np.array(y), np.array(sure)
    ana = metrikler(y, np.array(P["_ana"]), len(siniflar))
    diger = {a: metrikler(y, np.array(P[a]), len(siniflar)) for a in adlar if a != ana_ad}
    sonuc = {
        "metrik_adi": "macro_f1",
        "metrik_degeri": round(ana["macro_f1"], 4),
        "fps": round(1000.0 / float(np.mean(sure)), 1),
        "gecikme_ort_ms": round(float(np.mean(sure)), 3),
        "gecikme_p95_ms": round(float(np.percentile(sure, 95)), 3),
        "ornek_sayisi": int(len(y)),
        "ek_metrikler": {**{k: round(v, 4) for k, v in ana.items() if k != "macro_f1"},
                         **{f"{a}_{k}": round(v, 4) for a, m in diger.items() for k, v in m.items()
                            if k in ("macro_f1", "yanlis_alarm_orani")},
                         "tidl_kullanildi": 1 if (cnn and cnn.tidl) else 0},
    }
    args.sonuc.parent.mkdir(parents=True, exist_ok=True)
    args.sonuc.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(args.sonuc.parent / "tahminler.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["dosya_adi", "gercek", "tahmin"] + [f"tahmin_{a}" for a in adlar] + ["orijin_id"])
        w.writerows(satirlar)
    print(f"Model: {ana_ad}" + (f" ({'TIDL' if cnn.tidl else 'CPU'})" if cnn else ""))
    print(json.dumps(sonuc, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
