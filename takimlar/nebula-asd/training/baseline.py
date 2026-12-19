"""
T-07: Baseline modeller (G-20) — orijine göre öznitelikler üzerinde (K-14, K-16).

Üç aday:
1. kural    — eğitimsiz yön, tek eşik: orijine göre PWM'i en çok artan motor arızalı; artış eşiğin altındaysa saglam.
2. agac     — karar ağacı (spec'teki baseline), derinlik CV ile.
3. lojistik — çok sınıflı lojistik regresyon; PWM sapmaları + 1P + 2P bant öznitelikleri (16 sütun).

Seçim yalnız EĞİTİM verisinde, orijin grubu dışarıda çapraz doğrulamayla (aynı orijinin pencereleri iki tarafa
düşmez) yapılır; test-seti seçimde kullanılmaz. Rapor: test (K-16) ve drone dışı (G-25).
Kartta yalnız numpy gereksin diye modeller düz JSON yazılır: model/baseline.json.

Ortam: PC; numpy, scikit-learn. Kullanım: python3 training/baseline.py
"""

import json
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.tree import DecisionTreeClassifier

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
from onisleme import OZNITELIK_ADLARI, orijine_gore, oznitelikler  # noqa: E402
from tahmin import VBAT_VARSAYILAN, tahmin  # noqa: E402

VERI = KOK / "training" / "veri"
DERINLIKLER = (2, 3, 4, 6)
ESIKLER = np.arange(0.0, 8.01, 0.25)
LOJ_SUTUN = list(range(16))      # pwm_sapma_m1..4, log_1p_*, log_2p_*
LOJ_C = 0.3


def oznitelik_tablosu():
    onbellek = VERI / "oznitelikler.npz"
    v = np.load(VERI / "pencereler.npz")
    if onbellek.exists() and onbellek.stat().st_mtime > (VERI / "pencereler.npz").stat().st_mtime:
        return v, np.load(onbellek)["X"]
    vb = np.where(np.isfinite(v["vbat"]), v["vbat"], VBAT_VARSAYILAN)
    X = np.array([oznitelikler(h, p, b, f) for h, p, b, f in zip(v["ham"], v["pwm"], vb, v["fs"])])
    np.savez_compressed(onbellek, X=X)
    return v, X


def orijin_farki(X, orijin, rol):
    Xr = np.empty_like(X)
    for o in np.unique(orijin):
        m = orijin == o
        Xr[m] = orijine_gore(X[m], X[m & (rol == "referans")])
    return Xr


def egit(ad, X, y, derinlik=3):
    """Aday modeli eğitip JSON sözlüğü döndürür."""
    if ad == "kural":
        puan = [(f1_score(y, tahmin({"secili": "kural", "kural": {"esik": e}}, X), average="macro"), e)
                for e in ESIKLER]
        return {"esik": float(max(puan)[1])}
    if ad == "agac":
        t = DecisionTreeClassifier(max_depth=derinlik, min_samples_leaf=20, class_weight="balanced",
                                   random_state=0).fit(X, y).tree_
        deger = t.value[:, 0, :]
        return {"derinlik": derinlik, "sol": t.children_left.tolist(), "sag": t.children_right.tolist(),
                "ozellik": t.feature.tolist(), "esik": t.threshold.tolist(),
                "deger": (deger / deger.sum(axis=1, keepdims=True)).round(6).tolist()}
    if ad == "lojistik":
        Z = X[:, LOJ_SUTUN]
        ort, olc = Z.mean(axis=0), Z.std(axis=0) + 1e-9
        m = LogisticRegression(max_iter=4000, C=LOJ_C, class_weight="balanced").fit((Z - ort) / olc, y)
        return {"sutunlar": LOJ_SUTUN, "ortalama": ort.tolist(), "olcek": olc.tolist(),
                "agirlik": m.coef_.tolist(), "sapma": m.intercept_.tolist()}
    raise ValueError(ad)


def metrik(y, p, n):
    ariza = (y > 0) & (p > 0)
    return {"macro_f1": round(float(f1_score(y, p, average="macro", labels=range(n))), 3),
            "accuracy": round(float((y == p).mean()), 3),
            "ariza_var_yok_accuracy": round(float(((y > 0) == (p > 0)).mean()), 3),
            "yanlis_alarm_orani": round(float(((p > 0) & (y == 0)).sum() / max(1, (y == 0).sum())), 3),
            "motor_yerellestirme": round(float((y[ariza] == p[ariza]).mean()) if ariza.any() else 0.0, 3)}


def main():
    v, X = oznitelik_tablosu()
    siniflar = [str(s) for s in v["siniflar"]]
    y, orijin, rol, ayrim, drone = v["sinif"].astype(int), v["orijin"], v["rol"], v["ayrim"], v["drone"]
    Xr = orijin_farki(X, orijin, rol)
    olcum = rol == "olcum"
    E, T = olcum & (ayrim == "egitim"), olcum & (ayrim == "test")
    print(f"Pencere: eğitim {E.sum()}, test {T.sum()} (öznitelik {X.shape[1]})")

    # --- seçim: orijin grubu dışarıda CV (yalnız eğitim)
    adaylar = [("kural", None)] + [("agac", d) for d in DERINLIKLER] + [("lojistik", None)]
    cv = {}
    for ad, d in adaylar:
        yt, yp = [], []
        for g in np.unique(orijin[E]):
            tr, va = E & (orijin != g), E & (orijin == g)
            m = egit(ad, Xr[tr], y[tr], d or 3)
            yt += list(y[va])
            yp += list(tahmin({"secili": ad, ad: m}, Xr[va]))
        cv[f"{ad}{'' if d is None else f'_d{d}'}"] = round(float(f1_score(yt, yp, average="macro")), 3)
    print("Orijin dışı CV macro-F1 (eğitim): " + ", ".join(f"{k} {v}" for k, v in cv.items()))
    derinlik = max(DERINLIKLER, key=lambda d: cv[f"agac_d{d}"])
    en_iyi = {"kural": cv["kural"], "agac": cv[f"agac_d{derinlik}"], "lojistik": cv["lojistik"]}
    secili = max(en_iyi, key=en_iyi.get)
    print(f"Seçilen model (CV): {secili}")

    modeller = {"siniflar": siniflar, "ozellikler": list(OZNITELIK_ADLARI), "secili": secili,
                "kural": egit("kural", Xr[E], y[E]), "agac": egit("agac", Xr[E], y[E], derinlik),
                "lojistik": egit("lojistik", Xr[E], y[E]),
                "egitim": {"pencere": int(E.sum()), "cv_macro_f1": cv}}

    rapor = {"cv": cv, "secili": secili, "test (K-16)": {}, "drone dışı (G-25)": {}}
    for ad in ("kural", "agac", "lojistik"):
        rapor["test (K-16)"][ad] = metrik(y[T], tahmin(modeller, Xr[T], ad), len(siniflar))
    for te in np.unique(drone):
        tr, ts = olcum & (drone != te), olcum & (drone == te)
        rapor["drone dışı (G-25)"][f"{te} test"] = {
            ad: metrik(y[ts], tahmin({"secili": ad, ad: egit(ad, Xr[tr], y[tr], derinlik)}, Xr[ts]), len(siniflar))
            for ad in ("kural", "agac", "lojistik")}

    (KOK / "model").mkdir(exist_ok=True)
    (KOK / "model" / "baseline.json").write_text(json.dumps(modeller, ensure_ascii=False), encoding="utf-8")
    (KOK / "training" / "baseline_rapor.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=2),
                                                          encoding="utf-8")
    for bolum in ("test (K-16)", "drone dışı (G-25)"):
        print(f"\n{bolum}")
        if bolum.startswith("test"):
            for ad, m in rapor[bolum].items():
                print(f"  {ad:9s} " + "  ".join(f"{k} {v}" for k, v in m.items()))
        else:
            for te, d in rapor[bolum].items():
                for ad, m in d.items():
                    print(f"  {te} {ad:9s} " + "  ".join(f"{k} {v}" for k, v in m.items()))


if __name__ == "__main__":
    main()
