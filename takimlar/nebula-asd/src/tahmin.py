"""
Kartta çalışan tahmin: yalnız numpy (scikit-learn gerekmez). Girdi, orijine göre öznitelikler
(src/onisleme.py orijine_gore). Sınıf indeksleri test-seti/siniflar.txt sırasındadır: 0 = saglam, 1..4 = mN_bant.
"""

import json

import numpy as np

VBAT_VARSAYILAN = 3.5   # pil gerilimi olmayan eski kayıtlar ve vbat_mv = 0 için (V)


def kural_tahmin(Xr, esik):
    """Orijine göre PWM'i en çok artan motor arızalı; en büyük artış eşiğin altındaysa saglam (0)."""
    Xr = np.atleast_2d(Xr)
    artis = Xr[:, :4]
    en = artis.argmax(axis=1)
    return np.where(artis.max(axis=1) >= esik, en + 1, 0)


def agac_yukle(yol):
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def agac_olasilik(model, Xr):
    Xr = np.atleast_2d(Xr)
    sol, sag = np.asarray(model["sol"]), np.asarray(model["sag"])
    oz, esik, deger = np.asarray(model["ozellik"]), np.asarray(model["esik"]), np.asarray(model["deger"])
    dugum = np.zeros(len(Xr), dtype=np.int64)
    while True:
        ic = sol[dugum] != -1
        if not ic.any():
            break
        d = dugum[ic]
        sola = Xr[np.flatnonzero(ic), oz[d]] <= esik[d]
        dugum[ic] = np.where(sola, sol[d], sag[d])
    return deger[dugum]


def agac_tahmin(model, Xr):
    return agac_olasilik(model, Xr).argmax(axis=1)


def lojistik_tahmin(model, Xr):
    """Çok sınıflı lojistik regresyon: standardize -> doğrusal -> argmax (softmax sırayı değiştirmez)."""
    Xr = np.atleast_2d(Xr)[:, model["sutunlar"]]
    z = (Xr - np.asarray(model["ortalama"])) / np.asarray(model["olcek"])
    return (z @ np.asarray(model["agirlik"]).T + np.asarray(model["sapma"])).argmax(axis=1)


def tahmin(modeller, Xr, ad=None):
    """modeller: model/baseline.json içeriği. ad verilmezse seçili model."""
    ad = ad or modeller["secili"]
    if ad == "kural":
        return kural_tahmin(Xr, modeller["kural"]["esik"])
    if ad == "agac":
        return agac_tahmin(modeller["agac"], Xr)
    if ad == "lojistik":
        return lojistik_tahmin(modeller["lojistik"], Xr)
    raise ValueError(ad)
