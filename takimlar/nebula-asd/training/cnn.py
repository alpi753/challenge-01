"""
T-08: 1D CNN (G-21) — orijine göre spektrum farkı + PWM sapması -> 5 sınıf. numpy ile eğitilir, ONNX'e yazılır.

Neden numpy: eğitim ortamına ek çerçeve (PyTorch vb.) gerekmez; ileri/geri geçiş açıkça bu dosyadadır.
ONNX çıktısı standart operatörlerden oluşur (Conv, Relu, MaxPool, GlobalAveragePool, Concat, Gemm) ve TIDL'e
derlenir (T-09). 1D konvolüsyon, TIDL'de olgun yol olduğu için (1, k) çekirdekli Conv2d olarak yazılır (spec 03).

Girişler (her pencere, src/onisleme.py):
  spektrum: 1 x 6 x 1 x 256 — log10 PSD (ax..gz, 0-820 Hz) eksi orijin referansının ortalaması, kanal başına
            standardize (cnn.json: norm_ort, norm_olcek)
  oznitelik: 1 x 16 — orijine göre bant öznitelikleri (PWM sapması 4, 1P 6, 2P 6; src/onisleme.py), standardize
             (cnn.json: oz_ort, oz_olcek). Lojistik modelin (K-17) girdisiyle aynı.
Çıkış: logits 1 x 5 (sıra test-seti/siniflar.txt).

Ağ ("geniş + derin"):
  derin:  Conv(6->16,k7)+ReLU+MaxPool2 -> Conv(16->32,k5)+ReLU+MaxPool2 -> Conv(32->32,k3)+ReLU -> GAP(32)
          -> Concat(oznitelik 16) -> Gemm(48->32)+ReLU (+dropout eğitimde) -> Gemm(32->5)
  geniş:  Gemm(oznitelik 16 -> 5)   (doğrudan doğrusal yol; lojistik modele denk)
  logits = derin + geniş

Seçim (K-18): yalnız eğitim verisinde 5 katlı orijin dışı CV; lojistik modelle karşılaştırılır. Soğuk başlangıçlı CNN
lojistiğin altında kaldı (0,45–0,48 / 0,53); geniş yol lojistikle başlatılıp 3 epok ince ayar yapılan model 0,531.
Kullanım: python3 training/cnn.py [--cv] ; çıktı model/cnn.onnx, model/cnn.json, model/kalibrasyon.npz
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK / "training"))
from onisleme import spektrum  # noqa: E402
from baseline import oznitelik_tablosu, orijin_farki  # noqa: E402

VERI = KOK / "training" / "veri"
# Sıcak başlangıç (K-18): geniş yol lojistik modelle başlar, derin yolun çıkış ağırlığı sıfırdan; kısa ve yavaş ince ayar.
# 5 katlı orijin dışı CV (eğitim): soğuk başlangıç 30 epok 0,454 / 10 epok 0,466–0,479; sıcak 0 epok (= lojistik) 0,530,
# sıcak 3 epok 0,531, sıcak 8 epok 0,518 -> 3 epok seçildi.
AYAR = dict(epok=3, grup=64, oran=5e-4, agirlik_cezasi=1e-4, dropout=0.5, kaydirma=3, gurultu=0.05, tohum=0)
LOJ_C = 0.3


# ---------------------------------------------------------------- veri
def spektrum_tablosu(v):
    onbellek = VERI / "spektrum.npz"
    if onbellek.exists() and onbellek.stat().st_mtime > (VERI / "pencereler.npz").stat().st_mtime:
        return np.load(onbellek)["S"]
    S = np.array([spektrum(h, f) for h, f in zip(v["ham"], v["fs"])], dtype=np.float32)
    np.savez_compressed(onbellek, S=S)
    return S


def girisler(v, S, Xr):
    """Orijin farkı spektrum (N,6,256) ve orijine göre bant öznitelikleri (N,16)."""
    orijin, rol = v["orijin"], v["rol"]
    D = np.empty_like(S)
    for o in np.unique(orijin):
        m = orijin == o
        D[m] = S[m] - S[m & (rol == "referans")].mean(axis=0)
    return D, Xr[:, :16].astype(np.float32)


# ---------------------------------------------------------------- katmanlar
def conv_ileri(x, W, b):
    """x (N,C,L), W (F,C,k), 'same' dolgu. Çıkış (N,F,L) ve geri geçiş için sütunlar."""
    N, C, L = x.shape
    F, _, k = W.shape
    p = k // 2
    xp = np.pad(x, ((0, 0), (0, 0), (p, p)))
    sut = np.lib.stride_tricks.sliding_window_view(xp, k, axis=2)        # N,C,L,k
    sut = sut.transpose(0, 2, 1, 3).reshape(N, L, C * k)
    y = sut @ W.reshape(F, C * k).T + b                                   # N,L,F
    return y.transpose(0, 2, 1), sut


def conv_geri(dy, sut, x_sekli, W):
    N, C, L = x_sekli
    F, _, k = W.shape
    p = k // 2
    dyt = dy.transpose(0, 2, 1)                                           # N,L,F
    dW = np.einsum("nlf,nlc->fc", dyt, sut).reshape(W.shape)
    db = dyt.sum(axis=(0, 1))
    dsut = (dyt @ W.reshape(F, C * k)).reshape(N, L, C, k)
    dxp = np.zeros((N, C, L + 2 * p), dtype=dy.dtype)
    for j in range(k):
        dxp[:, :, j:j + L] += dsut[:, :, :, j].transpose(0, 2, 1)
    return dxp[:, :, p:p + L], dW, db


def havuz_ileri(x):
    N, F, L = x.shape
    r = x.reshape(N, F, L // 2, 2)
    i = r.argmax(axis=3)
    return np.take_along_axis(r, i[..., None], axis=3)[..., 0], i


def havuz_geri(dy, i, sekil):
    N, F, L = sekil
    d = np.zeros((N, F, L // 2, 2), dtype=dy.dtype)
    np.put_along_axis(d, i[..., None], dy[..., None], axis=3)
    return d.reshape(N, F, L)


# ---------------------------------------------------------------- model
def model_kur(rng):
    def he(*s, fan):
        return (rng.standard_normal(s) * np.sqrt(2.0 / fan)).astype(np.float32)
    return {"W1": he(16, 6, 7, fan=42), "b1": np.zeros(16, np.float32),
            "W2": he(32, 16, 5, fan=80), "b2": np.zeros(32, np.float32),
            "W3": he(32, 32, 3, fan=96), "b3": np.zeros(32, np.float32),
            "W4": he(32, 48, fan=48), "b4": np.zeros(32, np.float32),
            "W5": he(5, 32, fan=32), "b5": np.zeros(5, np.float32),
            "W6": (rng.standard_normal((5, 16)) * 0.01).astype(np.float32)}


def ileri(P, x, p, egitim=False, rng=None, dropout=0.0):
    a = {}
    z1, a["s1"] = conv_ileri(x, P["W1"], P["b1"]); r1 = np.maximum(z1, 0)
    h1, a["i1"] = havuz_ileri(r1)
    z2, a["s2"] = conv_ileri(h1, P["W2"], P["b2"]); r2 = np.maximum(z2, 0)
    h2, a["i2"] = havuz_ileri(r2)
    z3, a["s3"] = conv_ileri(h2, P["W3"], P["b3"]); r3 = np.maximum(z3, 0)
    g = r3.mean(axis=2)
    c = np.concatenate([g, p], axis=1)
    z4 = c @ P["W4"].T + P["b4"]; r4 = np.maximum(z4, 0)
    if egitim and dropout > 0:
        maske = (rng.random(r4.shape) >= dropout) / (1 - dropout)
        r4 = r4 * maske
    else:
        maske = None
    out = r4 @ P["W5"].T + P["b5"] + p @ P["W6"].T
    a.update(x=x, p=p, z1=z1, h1=h1, z2=z2, h2=h2, z3=z3, r3=r3, c=c, z4=z4, r4=r4, maske=maske)
    return out, a


def geri(P, a, dout):
    G = {}
    G["W5"] = dout.T @ a["r4"]; G["b5"] = dout.sum(0); G["W6"] = dout.T @ a["p"]
    dr4 = dout @ P["W5"]
    if a["maske"] is not None:
        dr4 = dr4 * a["maske"]
    dz4 = dr4 * (a["z4"] > 0)
    G["W4"] = dz4.T @ a["c"]; G["b4"] = dz4.sum(0)
    dg = (dz4 @ P["W4"])[:, :32]
    L3 = a["r3"].shape[2]
    dz3 = np.repeat(dg[:, :, None], L3, axis=2) / L3 * (a["z3"] > 0)
    dh2, G["W3"], G["b3"] = conv_geri(dz3, a["s3"], a["h2"].shape, P["W3"])
    dz2 = havuz_geri(dh2, a["i2"], a["z2"].shape) * (a["z2"] > 0)
    dh1, G["W2"], G["b2"] = conv_geri(dz2, a["s2"], a["h1"].shape, P["W2"])
    dz1 = havuz_geri(dh1, a["i1"], a["z1"].shape) * (a["z1"] > 0)
    _, G["W1"], G["b1"] = conv_geri(dz1, a["s1"], a["x"].shape, P["W1"])
    return G


def kayip(out, y, w):
    z = out - out.max(axis=1, keepdims=True)
    pr = np.exp(z); pr /= pr.sum(axis=1, keepdims=True)
    n = len(y)
    agirlik = w[y]
    L = -(agirlik * np.log(pr[np.arange(n), y] + 1e-12)).sum() / agirlik.sum()
    d = pr.copy(); d[np.arange(n), y] -= 1
    return L, d * (agirlik / agirlik.sum())[:, None]


def sicak_model(p, y, rng):
    """Geniş yolu lojistik regresyonla (K-17 ile aynı C ve sınıf ağırlığı) başlatır; derin yolun çıkışı sıfır."""
    from sklearn.linear_model import LogisticRegression
    m = LogisticRegression(max_iter=4000, C=LOJ_C, class_weight="balanced").fit(p, y)
    P = model_kur(rng)
    P["W6"] = m.coef_.astype(np.float32)
    P["b5"] = m.intercept_.astype(np.float32)
    P["W5"][:] = 0
    return P


def egit(x, p, y, n_sinif, ayar=AYAR, sessiz=True):
    rng = np.random.default_rng(ayar["tohum"])
    P = sicak_model(p, y, rng)
    m = {k: np.zeros_like(v) for k, v in P.items()}
    s = {k: np.zeros_like(v) for k, v in P.items()}
    sayi = np.bincount(y, minlength=n_sinif).astype(np.float64)
    w = (len(y) / (n_sinif * np.maximum(sayi, 1))).astype(np.float32)
    t = 0
    for ep in range(ayar["epok"]):
        sira = rng.permutation(len(y))
        top = 0.0
        for i in range(0, len(y), ayar["grup"]):
            j = sira[i:i + ayar["grup"]]
            xb = x[j]
            if ayar["kaydirma"]:
                xb = np.roll(xb, rng.integers(-ayar["kaydirma"], ayar["kaydirma"] + 1), axis=2)
            if ayar["gurultu"]:
                xb = xb + ayar["gurultu"] * rng.standard_normal(xb.shape).astype(np.float32)
            out, a = ileri(P, xb, p[j], True, rng, ayar["dropout"])
            L, d = kayip(out, y[j], w)
            G = geri(P, a, d)
            t += 1
            for k in P:
                g = G[k] + ayar["agirlik_cezasi"] * P[k] * (P[k].ndim > 1)
                m[k] = 0.9 * m[k] + 0.1 * g
                s[k] = 0.999 * s[k] + 0.001 * g * g
                P[k] -= (ayar["oran"] * (m[k] / (1 - 0.9 ** t)) / (np.sqrt(s[k] / (1 - 0.999 ** t)) + 1e-8)).astype(np.float32)
            top += L * len(j)
        if not sessiz and (ep % 5 == 4 or ep == 0):
            print(f"    epok {ep + 1:2d} kayıp {top / len(y):.4f}")
    return P


def tahmin(P, x, p, grup=512):
    return np.concatenate([ileri(P, x[i:i + grup], p[i:i + grup])[0] for i in range(0, len(x), grup)])


# ---------------------------------------------------------------- doğrulama araçları
def turev_kontrolu():
    rng = np.random.default_rng(1)
    P = model_kur(rng)
    x = rng.standard_normal((3, 6, 256)).astype(np.float64)
    p = rng.standard_normal((3, 16)).astype(np.float64)
    P = {k: v.astype(np.float64) for k, v in P.items()}
    y = np.array([0, 2, 4])
    w = np.ones(5)
    out, a = ileri(P, x, p)
    _, d = kayip(out, y, w)
    G = geri(P, a, d)
    en_kotu = 0.0
    for k in ("W1", "b1", "W2", "W3", "W4", "b5", "W6"):
        for _ in range(4):
            idx = tuple(rng.integers(0, n) for n in P[k].shape)
            e = 1e-5
            P[k][idx] += e; Lp = kayip(ileri(P, x, p)[0], y, w)[0]
            P[k][idx] -= 2 * e; Lm = kayip(ileri(P, x, p)[0], y, w)[0]
            P[k][idx] += e
            sayisal = (Lp - Lm) / (2 * e)
            en_kotu = max(en_kotu, abs(sayisal - G[k][idx]) / max(1e-8, abs(sayisal) + abs(G[k][idx])))
    return en_kotu


def onnx_yaz(P, yol):
    import onnx
    from onnx import TensorProto, helper, numpy_helper

    def t(ad, a):
        return numpy_helper.from_array(np.asarray(a, np.float32), ad)
    init = [t("W1", P["W1"][:, :, None, :]), t("b1", P["b1"]), t("W2", P["W2"][:, :, None, :]), t("b2", P["b2"]),
            t("W3", P["W3"][:, :, None, :]), t("b3", P["b3"]), t("W4", P["W4"]), t("b4", P["b4"]),
            t("W5", P["W5"]), t("b5", P["b5"])]
    n = helper.make_node
    dugum = [
        n("Conv", ["spektrum", "W1", "b1"], ["c1"], kernel_shape=[1, 7], pads=[0, 3, 0, 3]),
        n("Relu", ["c1"], ["r1"]), n("MaxPool", ["r1"], ["p1"], kernel_shape=[1, 2], strides=[1, 2]),
        n("Conv", ["p1", "W2", "b2"], ["c2"], kernel_shape=[1, 5], pads=[0, 2, 0, 2]),
        n("Relu", ["c2"], ["r2"]), n("MaxPool", ["r2"], ["p2"], kernel_shape=[1, 2], strides=[1, 2]),
        n("Conv", ["p2", "W3", "b3"], ["c3"], kernel_shape=[1, 3], pads=[0, 1, 0, 1]),
        n("Relu", ["c3"], ["r3"]), n("GlobalAveragePool", ["r3"], ["g"]), n("Flatten", ["g"], ["gd"], axis=1),
        n("Concat", ["gd", "oznitelik"], ["cc"], axis=1),
        n("Gemm", ["cc", "W4", "b4"], ["d4"], transB=1), n("Relu", ["d4"], ["r4"]),
        n("Gemm", ["r4", "W5", "b5"], ["derin"], transB=1),
        n("MatMul", ["oznitelik", "W6T"], ["genis"]),
        n("Add", ["derin", "genis"], ["logits"])]
    init.append(t("W6T", P["W6"].T))
    g = helper.make_graph(dugum, "nebula_cnn",
                          [helper.make_tensor_value_info("spektrum", TensorProto.FLOAT, [1, 6, 1, 256]),
                           helper.make_tensor_value_info("oznitelik", TensorProto.FLOAT, [1, 16])],
                          [helper.make_tensor_value_info("logits", TensorProto.FLOAT, [1, 5])], init)
    m = helper.make_model(g, opset_imports=[helper.make_opsetid("", 11)], producer_name="nebula-asd")
    m.ir_version = 7
    # Ara tensör boyutlarını grafiğe yaz: TIDL derleyicisi boyutu bilinmeyen katmanı kabul etmez
    # ("Unknown input dimension"; 19 Ara ilk derlemede 15 düğümün hepsi CPU'ya düştü).
    m = onnx.shape_inference.infer_shapes(m, strict_mode=True)
    onnx.checker.check_model(m)
    onnx.save(m, yol)


# ---------------------------------------------------------------- ana akış
def f1(y, pr, n):
    s = []
    for c in range(n):
        tp, fp, fn = np.sum((pr == c) & (y == c)), np.sum((pr == c) & (y != c)), np.sum((pr != c) & (y == c))
        s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return float(np.mean(s))


def metrik(y, pr, n):
    ariza = (y > 0) & (pr > 0)
    return {"macro_f1": round(f1(y, pr, n), 3), "accuracy": round(float((y == pr).mean()), 3),
            "ariza_var_yok_accuracy": round(float(((y > 0) == (pr > 0)).mean()), 3),
            "yanlis_alarm_orani": round(float(((pr > 0) & (y == 0)).sum() / max(1, (y == 0).sum())), 3),
            "motor_yerellestirme": round(float((y[ariza] == pr[ariza]).mean()) if ariza.any() else 0.0, 3)}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--cv", action="store_true", help="orijin dışı CV ve drone dışı ölçümü de yap")
    args = a.parse_args()

    print(f"Türev kontrolü (göreli hata, < 1e-4 beklenir): {turev_kontrolu():.2e}")
    v, X = oznitelik_tablosu()
    siniflar = [str(s) for s in v["siniflar"]]
    n = len(siniflar)
    t0 = time.time()
    S = spektrum_tablosu(v)
    D, Pw = girisler(v, S, orijin_farki(X, v["orijin"], v["rol"]))
    print(f"Spektrum: {D.shape} ({time.time() - t0:.0f} s)")
    y, orijin, rol, ayrim, drone = v["sinif"].astype(int), v["orijin"], v["rol"], v["ayrim"], v["drone"]
    olcum = rol == "olcum"
    E, T = olcum & (ayrim == "egitim"), olcum & (ayrim == "test")
    ort = D[E].mean(axis=(0, 2)); olc = D[E].std(axis=(0, 2)) + 1e-6
    Dn = ((D - ort[None, :, None]) / olc[None, :, None]).astype(np.float32)
    oz_ort = Pw[E].mean(axis=0); oz_olc = Pw[E].std(axis=0) + 1e-6
    Pw = ((Pw - oz_ort) / oz_olc).astype(np.float32)

    rapor = {"ayar": AYAR}
    if args.cv:
        yt, yp = [], []
        gruplar = np.unique(orijin[E])
        np.random.default_rng(0).shuffle(gruplar)
        for k in np.array_split(gruplar, 5):                      # 5 katlı orijin dışı CV
            va = E & np.isin(orijin, k); tr = E & ~np.isin(orijin, k)
            P = egit(Dn[tr], Pw[tr], y[tr], n)
            yt += list(y[va]); yp += list(tahmin(P, Dn[va], Pw[va]).argmax(1))
        rapor["cv_macro_f1"] = round(f1(np.array(yt), np.array(yp), n), 3)
        print(f"Orijin dışı 5 katlı CV macro-F1 (eğitim): {rapor['cv_macro_f1']}")
        rapor["drone dışı (G-25)"] = {}
        for te in np.unique(drone):
            tr, ts = olcum & (drone != te), olcum & (drone == te)
            P = egit(Dn[tr], Pw[tr], y[tr], n)
            rapor["drone dışı (G-25)"][f"{te} test"] = metrik(y[ts], tahmin(P, Dn[ts], Pw[ts]).argmax(1), n)
            print(f"  drone dışı, {te} test: {rapor['drone dışı (G-25)'][f'{te} test']}")

    t0 = time.time()
    P = egit(Dn[E], Pw[E], y[E], n, sessiz=False)
    print(f"Eğitim: {E.sum()} pencere, {time.time() - t0:.0f} s")
    rapor["test (K-16)"] = metrik(y[T], tahmin(P, Dn[T], Pw[T]).argmax(1), n)
    print(f"Test (K-16): {rapor['test (K-16)']}")

    (KOK / "model").mkdir(exist_ok=True)
    onnx_yaz(P, KOK / "model" / "cnn.onnx")
    import onnxruntime as ort_
    s = ort_.InferenceSession(str(KOK / "model" / "cnn.onnx"), providers=["CPUExecutionProvider"])
    i = np.flatnonzero(T)[:50]
    o_onnx = np.concatenate([s.run(None, {"spektrum": Dn[k][None, :, None, :], "oznitelik": Pw[k][None]})[0] for k in i])
    fark = float(np.abs(o_onnx - tahmin(P, Dn[i], Pw[i])).max())
    print(f"ONNX ile numpy çıkış farkı (en büyük): {fark:.2e}")
    assert fark < 1e-3

    rapor["onnx_numpy_fark"] = fark
    json.dump({"tur": "cnn", "siniflar": siniflar, "norm_ort": ort.tolist(), "norm_olcek": olc.tolist(),
               "oz_ort": oz_ort.tolist(), "oz_olcek": oz_olc.tolist(), "oz_sutunlar": list(range(16)),
               "girisler": {"spektrum": [1, 6, 1, 256], "oznitelik": [1, 16]}, "cikis": "logits",
               "rapor": rapor}, open(KOK / "model" / "cnn.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # TIDL kalibrasyonu: eğitim pencerelerinden sınıf başına dengeli 100 örnek
    rng = np.random.default_rng(0)
    sec = np.concatenate([rng.choice(np.flatnonzero(E & (y == c)), 20, replace=False) for c in range(n)])
    np.savez_compressed(KOK / "model" / "kalibrasyon.npz", spektrum=Dn[sec][:, :, None, :], oznitelik=Pw[sec])
    (KOK / "training" / "cnn_rapor.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
    from onnx_bol import bol, dogrula    # TIDL için omurga / baş bölmesi (T-09)
    bol()
    print(f"Omurga + CPU başı ile tam model farkı: {dogrula():.2e}")
    print("Yazıldı: model/cnn.onnx, model/cnn.json, training/cnn_rapor.json, model/kalibrasyon.npz")


if __name__ == "__main__":
    main()
