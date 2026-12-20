"""
CNN çıkarımı (K-18). Evrişim omurgası ONNX Runtime ile çalışır: TIDL artefaktı varsa ve TIDLExecutionProvider
kullanılabiliyorsa hızlandırıcıda (C7x/MMA, INT8), yoksa CPU'da (FP32). Sınıflandırıcı başı (Concat + 2 Gemm +
doğrusal yol) ve ön işleme (spektrum, orijin farkı, standardizasyon) CPU'da, numpy ile.

Omurga seçimi:  NEBULA_OMURGA=gap (varsayılan; model/cnn_omurga.onnx, artefakt model/tidl/)
                NEBULA_OMURGA=gapsiz (model/cnn_omurga_gapsiz.onnx, artefakt model/tidl_gapsiz/; ortalama CPU'da)
Sağlayıcı:      NEBULA_SAGLAYICI=tidl | cpu | otomatik (varsayılan: artefakt varsa TIDL denenir)
"""

import json
import os
from pathlib import Path

import numpy as np

from onisleme import spektrum

OMURGALAR = {"gap": ("cnn_omurga.onnx", "tidl"), "gapsiz": ("cnn_omurga_gapsiz.onnx", "tidl_gapsiz")}


class CNN:
    def __init__(self, model_dizini):
        import onnxruntime as ort
        d = Path(model_dizini)
        self.ayar = json.loads((d / "cnn.json").read_text(encoding="utf-8"))
        self.norm_ort = np.asarray(self.ayar["norm_ort"], np.float32)[:, None]
        self.norm_olcek = np.asarray(self.ayar["norm_olcek"], np.float32)[:, None]
        self.oz_ort = np.asarray(self.ayar["oz_ort"], np.float32)
        self.oz_olcek = np.asarray(self.ayar["oz_olcek"], np.float32)
        self.oz_sutun = self.ayar["oz_sutunlar"]
        self.bas = {k: np.asarray(v, np.float32) for k, v in self.ayar["bas"].items()}

        self.omurga = os.environ.get("NEBULA_OMURGA", "gap")
        dosya, artefakt_ad = OMURGALAR[self.omurga]
        artefakt = d / artefakt_ad
        istek = os.environ.get("NEBULA_SAGLAYICI", "otomatik")
        mevcut = ort.get_available_providers()
        self.tidl = istek in ("tidl", "otomatik") and artefakt.is_dir() and "TIDLExecutionProvider" in mevcut
        if istek == "tidl" and not self.tidl:
            raise RuntimeError(f"TIDL istendi ama kullanılamıyor (artefakt {artefakt}: {artefakt.is_dir()}, "
                               f"sağlayıcılar: {mevcut})")
        if self.tidl:
            saglayici = ["TIDLExecutionProvider", "CPUExecutionProvider"]
            secenek = [{"artifacts_folder": str(artefakt), "debug_level": 0}, {}]
        else:
            saglayici, secenek = ["CPUExecutionProvider"], [{}]
        self.oturum = ort.InferenceSession(str(d / dosya), providers=saglayici, provider_options=secenek)

    def referans(self, pencereler, fs):
        """Orijin referansı: referans pencerelerinin spektrum ortalaması. pencereler: [(ham, pwm, vbat), ...]"""
        return np.mean([spektrum(h, fs) for h, _, _ in pencereler], axis=0)

    def girisler(self, ham, fs, ref_spektrum, oznitelik_farki):
        s = (spektrum(ham, fs) - ref_spektrum - self.norm_ort) / self.norm_olcek
        q = (np.asarray(oznitelik_farki, np.float32)[self.oz_sutun] - self.oz_ort) / self.oz_olcek
        return s[None, :, None, :].astype(np.float32), q[None].astype(np.float32)

    def logits(self, girisler):
        s, q = girisler
        g = self.oturum.run(None, {"spektrum": s})[0]
        g = g.mean(axis=(2, 3)) if g.shape[-1] > 1 else g.reshape(1, -1)      # gapsiz omurgada ortalama CPU'da
        b = self.bas
        h = np.maximum(np.concatenate([g, q], axis=1) @ b["W4"].T + b["b4"], 0)
        return h @ b["W5"].T + b["b5"] + q @ b["W6T"]

    def tahmin(self, girisler):
        return int(np.argmax(self.logits(girisler)[0]))
