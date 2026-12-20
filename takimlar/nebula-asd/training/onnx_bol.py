"""
T-09: model/cnn.onnx'u TIDL'e uygun parçalara böler (K-18 ek, 19 Ara).

İlk TIDL derlemesinde tam model (iki giriş, 2D Concat/Gemm/MatMul kuyruğu) ağ optimizasyonunda hata verdi.
Çözüm: tek girişli, dört boyutlu evrişim omurgası TIDL'de; sınıflandırıcı başı CPU'da (numpy).

Çıktılar:
  model/cnn_omurga.onnx         spektrum (1,6,1,256) -> g  (1,32,1,1)   Conv..GlobalAveragePool  (birinci tercih)
  model/cnn_omurga_gapsiz.onnx  spektrum (1,6,1,256) -> r3 (1,32,1,64)  Conv..son ReLU; ortalama CPU'da (yedek)
  model/cnn.json 'bas'          baş ağırlıkları: W4 (32x48), b4, W5 (5x32), b5, W6T (16x5)
Baş: g (32) ++ oznitelik (16) -> Gemm(W4,b4) -> ReLU -> Gemm(W5,b5) + oznitelik @ W6T = logits.

Kullanım: python3 training/onnx_bol.py   (training/cnn.py da eğitimden sonra çağırır)
"""

import json
from pathlib import Path

import numpy as np
import onnx
from onnx import numpy_helper, shape_inference, utils

KOK = Path(__file__).resolve().parents[1]
M = KOK / "model"


def bol():
    tam = M / "cnn.onnx"
    for cikis, ad in (("g", "cnn_omurga.onnx"), ("r3", "cnn_omurga_gapsiz.onnx")):
        utils.extract_model(str(tam), str(M / ad), ["spektrum"], [cikis])
        m = shape_inference.infer_shapes(onnx.load(M / ad), strict_mode=True)
        m.ir_version = 7
        onnx.checker.check_model(m)
        onnx.save(m, M / ad)
    agirlik = {i.name: numpy_helper.to_array(i) for i in onnx.load(tam).graph.initializer}
    ayar = json.loads((M / "cnn.json").read_text(encoding="utf-8"))
    ayar["omurga"] = "cnn_omurga.onnx"
    ayar["bas"] = {k: agirlik[k].tolist() for k in ("W4", "b4", "W5", "b5", "W6T")}
    (M / "cnn.json").write_text(json.dumps(ayar, ensure_ascii=False), encoding="utf-8")


def bas(ayar, g, q):
    """CPU'da sınıflandırıcı başı. g: (N,32), q: (N,16) standardize öznitelik."""
    b = {k: np.asarray(v, np.float32) for k, v in ayar["bas"].items()}
    h = np.maximum(np.concatenate([g, q], axis=1) @ b["W4"].T + b["b4"], 0)
    return h @ b["W5"].T + b["b5"] + q @ b["W6T"]


def dogrula():
    import onnxruntime as ort
    ayar = json.loads((M / "cnn.json").read_text(encoding="utf-8"))
    k = np.load(M / "kalibrasyon.npz")
    tam = ort.InferenceSession(str(M / "cnn.onnx"), providers=["CPUExecutionProvider"])
    om = ort.InferenceSession(str(M / "cnn_omurga.onnx"), providers=["CPUExecutionProvider"])
    om2 = ort.InferenceSession(str(M / "cnn_omurga_gapsiz.onnx"), providers=["CPUExecutionProvider"])
    fark = 0.0
    for i in range(len(k["spektrum"])):
        s, q = k["spektrum"][i:i + 1].astype(np.float32), k["oznitelik"][i:i + 1].astype(np.float32)
        ref = tam.run(None, {"spektrum": s, "oznitelik": q})[0]
        a = bas(ayar, om.run(None, {"spektrum": s})[0].reshape(1, -1), q)
        b = bas(ayar, om2.run(None, {"spektrum": s})[0].mean(axis=(2, 3)), q)
        fark = max(fark, float(np.abs(a - ref).max()), float(np.abs(b - ref).max()))
    return fark


if __name__ == "__main__":
    bol()
    print(f"Omurga + CPU başı ile tam model farkı (en büyük): {dogrula():.2e}")
    for ad in ("cnn_omurga.onnx", "cnn_omurga_gapsiz.onnx"):
        m = onnx.load(M / ad)
        print(f"{ad}: {[n.op_type for n in m.graph.node]} -> "
              f"{[d.dim_value for d in m.graph.output[0].type.tensor_type.shape.dim]}")
